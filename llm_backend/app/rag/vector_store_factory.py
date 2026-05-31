# app/rag/vector_store_factory.py
"""
向量数据库工厂：根据配置创建 Chroma 或 Milvus 实例。

Milvus 部分双模式自动检测：
  - REST API v2：适用于 Milvus standalone/distributed (v2.4+)，用 HTTP 通信
  - pymilvus SDK：适用于 Milvus Lite (v2.3.x)，用 gRPC 通信
自动检测并选择合适的模式，避免 DescribeCollectionException (code=100)。
"""

import requests
from ..core.config import settings
from ..core.logger import logger

# 尝试导入 Chroma 相关模块
try:
    from langchain_chroma import Chroma
    CHROMA_AVAILABLE = True
except ImportError:
    CHROMA_AVAILABLE = False
    logger.warning("Chroma 依赖未安装，将无法使用 Chroma 向量数据库")

from .embedding.base import EmbeddingProvider


# ═══════════════════════════════════════════════════════════════
# REST API v2 可用性检测
# ═══════════════════════════════════════════════════════════════

def _check_milvus_rest_api(host: str, port: str) -> bool:
    """检测 Milvus 是否支持 REST API v2（v2.4+ 才有）。
    
    Milvus Lite (v2.3.x) 只提供 gRPC，不支持 /v2/vectordb/ 端点。
    """
    try:
        resp = requests.get(
            f"http://{host}:{port}/v2/vectordb/collections/list",
            timeout=5,
        )
        return resp.status_code == 200
    except Exception:
        return False


class MilvusRESTStore:
    """基于 Milvus REST API v2 的向量存储 wrapper。

    完全使用 HTTP 请求与 Milvus 通信，不依赖 pymilvus ORM 或 MilvusClient 的
    内部 insert 路径。每次 init 会强制 drop + recreate collection 以避免残留状态。
    """

    def __init__(self, embedding_fn, embedding_dim, host, port, collection_name):
        self._embedding_fn = embedding_fn
        self._collection_name = collection_name
        self._dim = embedding_dim
        self._base_url = f"http://{host}:{port}/v2/vectordb"

        self._ensure_collection()

    # ── REST helpers ──────────────────────────────────────────────

    def _rest_call(self, method, path, body=None):
        """统一 REST 调用，返回 JSON 或 raise"""
        url = f"{self._base_url}{path}"
        kwargs = {"timeout": 30}
        if body is not None:
            kwargs["json"] = body
        resp = requests.request(method, url, **kwargs)
        if resp.status_code != 200:
            raise RuntimeError(
                f"Milvus REST {method} {path} 失败 (HTTP {resp.status_code}): {resp.text[:500]}"
            )
        try:
            return resp.json()
        except ValueError:
            return {"raw": resp.text}

    # ── collection lifecycle ─────────────────────────────────────

    def _ensure_collection(self):
        """确保 collection 存在且处于 loaded 状态。

        策略：如果已存在则复用（保留已有数据）；不存在则创建 + 索引 + 加载。
        """
        cn = self._collection_name

        # 检查是否已存在
        exists = False
        try:
            desc = self._rest_call("GET", f"/collections/describe?collectionName={cn}")
            if desc.get("code") == 0:
                exists = True
                logger.info(f"Collection '{cn}' 已存在，复用")
        except RuntimeError:
            pass  # collection 不存在

        if not exists:
            # 1) 创建
            logger.info(f"创建 collection: '{cn}' (dim={self._dim})")
            create_resp = self._rest_call("POST", "/collections/create", {
                "collectionName": cn,
                "dimension": self._dim,
                "metricType": "COSINE",
                "autoID": True,
                "enableDynamicField": True,
            })
            if create_resp.get("code") != 0:
                raise RuntimeError(f"创建 collection 失败: {create_resp}")

            # 2) 创建索引
            logger.info(f"创建向量索引 (COSINE)...")
            idx_resp = self._rest_call("POST", "/indexes/create", {
                "collectionName": cn,
                "indexParams": [
                    {"fieldName": "vector", "indexName": "vector_idx",
                     "metricType": "COSINE"}
                ],
            })
            if idx_resp.get("code") != 0:
                raise RuntimeError(f"创建索引失败: {idx_resp}")

        # 3) 加载到内存（幂等操作，已加载则无副作用）
        logger.info(f"加载 collection 到内存...")
        load_resp = self._rest_call("POST", "/collections/load", {
            "collectionName": cn,
        })
        if load_resp.get("code") != 0:
            raise RuntimeError(f"加载 collection 失败: {load_resp}")

    # ── 公共接口 ─────────────────────────────────────────────────

    def add_documents(self, documents):
        """批量嵌入并存入 Milvus"""
        texts = [d.page_content for d in documents]
        metadatas = [d.metadata for d in documents]

        vectors = self._embedding_fn.embed_documents(texts)

        data = []
        for text, meta, vec in zip(texts, metadatas, vectors):
            record = {"vector": list(vec), "text": text}
            if meta:
                for k, v in meta.items():
                    record[k] = "" if v is None else str(v)
            data.append(record)

        resp = self._rest_call("POST", "/entities/insert", {
            "collectionName": self._collection_name,
            "data": data,
        })
        if resp.get("code") != 0:
            raise RuntimeError(f"实体插入失败: {resp}")

        # flush 确保数据立即可搜索
        try:
            self._rest_call("POST", "/entities/flush", {
                "collectionName": self._collection_name,
            })
        except Exception:
            pass  # flush 失败不影响主流程

        return resp

    def similarity_search(self, query, k=4, **kwargs):
        """相似性搜索"""
        from langchain_core.documents import Document as _Doc

        query_vector = list(self._embedding_fn.embed_query(query))
        expr = kwargs.pop("expr", None)
        ef = kwargs.pop("ef", max(k * 2, 32))
        kwargs.pop("search_params", None)

        search_body = {
            "collectionName": self._collection_name,
            "data": [query_vector],
            "annsField": "vector",
            "limit": k,
            "outputFields": ["*"],
            "params": {"ef": ef},
        }
        if expr:
            search_body["filter"] = expr

        resp = self._rest_call("POST", "/entities/search", search_body)
        if resp.get("code") != 0:
            logger.error(f"搜索失败: {resp}")
            return []

        docs = []
        results = resp.get("data", [])
        for result_list in results:
            for hit in result_list:
                entity = {}
                if isinstance(hit, list):
                    for item in hit:
                        entity[item["key"]] = item["value"]
                elif isinstance(hit, dict):
                    entity = hit
                text = entity.pop("text", "")
                entity.pop("vector", None)
                entity.pop("id", None)
                entity.pop("score", None)
                docs.append(_Doc(page_content=text, metadata=entity))
        return docs


# ═══════════════════════════════════════════════════════════════
# Milvus Lite 显式 Schema 字段定义
# ═══════════════════════════════════════════════════════════════
# 由于 enable_dynamic_field=True 在 Milvus Lite (v2.3.x) 的 SQLite 后端
# 会触发 DescribeCollectionException (code=100)，因此使用显式预定义 Schema。
# 所有已知的标量元数据字段在此声明；未知字段在写入时序列化为 extra_fields JSON。

# 元数据字段 → max_length 映射（text 和 extra_fields 单独处理）
_SCALAR_FIELD_LENGTHS = {
    # ── 核心／必填字段 ──
    "company_name": 4096,
    "source": 65535,
    "filename": 4096,
    "file_name": 4096,
    "file_type": 512,
    "filetype": 512,  # document_io 使用的旧名称
    # ── 章节层级字段（可能包含长路径/完整标题） ──
    "chapter": 65535,
    "section": 65535,
    "subsection": 65535,
    "heading": 65535,
    "chapter_path": 65535,
    "chapter_index": 128,
    "total_chapters": 128,
    "item": 65535,
    "level_4": 65535,
    "level_5": 65535,
    # ── 切分索引 ──
    "chunk_index": 128,
    "total_chunks": 128,
    "sub_chunk_index": 128,
    "sub_chunk_total": 128,
    # ── PDF 解析信息 ──
    "page": 128,
    "total_pages": 128,
    "table_count": 128,
    "parse_method": 512,
    "page_number": 128,
    # ── 元数据增强器 ──
    "publish_date": 128,
    "content_type": 65535,
    "metadata_enhanced": 128,
    # ── 其他 ──
    "title": 65535,
    "keywords": 65535,
    "sections": 65535,
    "content_length": 128,
    "estimated_pages": 128,
    "contains_tables": 128,
}


class MilvusSDKStore:
    """基于 pymilvus MilvusClient（非 ORM）的向量存储 wrapper。

    适用于不支持 REST API v2 的 Milvus Lite 环境（Milvus v2.3.x）。
    使用显式预定义 Schema（非 enable_dynamic_field），彻底规避
    Milvus Lite SQLite 后端 DescribeCollectionException (code=100) 缓存 bug。
    """

    def __init__(self, embedding_fn, embedding_dim, host, port, collection_name):
        self._embedding_fn = embedding_fn
        self._collection_name = collection_name
        self._dim = embedding_dim
        self._host = host
        self._port = port

        from pymilvus import MilvusClient
        self._client = MilvusClient(uri=f"http://{host}:{port}")

        self._ensure_collection()

    # ── collection lifecycle ─────────────────────────────────────

    def _ensure_collection(self):
        """使用显式 Schema 创建 collection，关闭动态字段避免 Lite bug。

        策略: 如果 collection 已存在且 schema 匹配则复用（保留已有数据）。
        仅在 schema 不匹配或环境变量 MILVUS_FORCE_RECREATE=true 时才删除重建。

        pymilvus 2.6.x 兼容: 在 drop/create 之间添加等待 + release/reload
        循环，消除 gRPC handler 内部的 collection name→ID 缓存不一致问题。
        """
        from pymilvus import DataType
        import time
        import os

        cn = self._collection_name
        force_recreate = os.getenv("MILVUS_FORCE_RECREATE", "false").lower() in ("true", "1", "yes")

        # ── 检查是否已存在可复用的 collection ──
        exists = False
        schema_ok = False
        try:
            desc = self._client.describe_collection(cn)
            exists = True
            # 验证 schema 是否匹配：text 字段 VARCHAR(65535) + vector dim 匹配
            text_ok = False
            dim_ok = False
            for field in desc.get("fields", []):
                if field.get("name") == "text":
                    if field.get("params", {}).get("max_length", 0) == 65535:
                        text_ok = True
                if field.get("name") == "vector":
                    if field.get("params", {}).get("dim", 0) == self._dim:
                        dim_ok = True
            schema_ok = text_ok and dim_ok

            if schema_ok and not force_recreate:
                logger.info(
                    f"Collection '{cn}' 已存在且 schema 匹配 "
                    f"(dim={self._dim})，复用已有数据"
                )
                self._client.load_collection(cn)
                return
            elif force_recreate:
                logger.info(f"MILVUS_FORCE_RECREATE=true，将重建 collection '{cn}'")
            else:
                logger.warning(
                    f"Collection '{cn}' schema 不匹配 (text_ok={text_ok}, dim_ok={dim_ok})，"
                    f"将删除重建"
                )
        except Exception:
            logger.info(f"Collection '{cn}' 不存在，将新建")

        # ── 删除旧 collection（如有） ──
        if exists:
            logger.info(f"删除旧 collection '{cn}'...")
            try:
                self._client.release_collection(cn)
                time.sleep(0.5)
            except Exception:
                pass
            self._client.drop_collection(cn)
            logger.warning(f"已 drop 旧 collection '{cn}'")
            time.sleep(2.0)

        # 1) 构建显式 Schema
        logger.info(f"构建显式 Schema: '{cn}' (dim={self._dim}, scalar_fields={len(_SCALAR_FIELD_LENGTHS)})")
        schema = self._client.create_schema(
            auto_id=True,
            enable_dynamic_field=False,
        )
        schema.add_field("id", DataType.INT64, is_primary=True)
        schema.add_field("text", DataType.VARCHAR, max_length=65535)
        schema.add_field("vector", DataType.FLOAT_VECTOR, dim=self._dim)
        schema.add_field("extra_fields", DataType.VARCHAR, max_length=65535)

        for field_name, max_len in sorted(_SCALAR_FIELD_LENGTHS.items()):
            schema.add_field(field_name, DataType.VARCHAR, max_length=max_len)

        # 2) 创建索引参数
        index_params = self._client.prepare_index_params()
        index_params.add_index(
            field_name="vector",
            index_name="vector_idx",
            metric_type="COSINE",
            index_type="IVF_FLAT",
            params={"nlist": 128},
        )

        # 3) 创建 collection
        logger.info(f"创建 collection: '{cn}'")
        self._client.create_collection(
            collection_name=cn,
            schema=schema,
            index_params=index_params,
            timeout=60,
        )

        # 4) 加载到内存
        logger.info(f"加载 collection 到内存...")
        self._client.load_collection(cn)

        # 5) 验证 collection Schema
        time.sleep(1.0)
        desc = self._client.describe_collection(cn)
        for field in desc.get("fields", []):
            if field.get("name") == "text":
                actual_max = field.get("params", {}).get("max_length", 0)
                if actual_max != 65535:
                    raise RuntimeError(
                        f"Schema 不匹配！text 字段 max_length={actual_max}（预期 65535）。"
                        f"旧 collection 未正确清理，请手动删除后重试。"
                    )
                logger.info(
                    f"Collection '{cn}' 验证通过 (text VARCHAR({actual_max}), "
                    f"dim={desc.get('fields',[{}])[2].get('params',{}).get('dim','?')})"
                )
                break

    # ── 公共接口 ─────────────────────────────────────────────────

    def add_documents(self, documents):
        """批量嵌入并存入 Milvus。

        已知字段直接写入对应列；未知字段序列化为 extra_fields JSON，
        避免触发动态 schema 推断（Milvus Lite bug 的根源）。
        """
        import json as _json
        known = _SCALAR_FIELD_LENGTHS

        texts = [d.page_content for d in documents]
        metadatas = [d.metadata for d in documents]
        vectors = self._embedding_fn.embed_documents(texts)

        data = []
        for text, meta, vec in zip(texts, metadatas, vectors):
            record = {"vector": list(vec), "text": text}
            extra = {}
            if meta:
                for k, v in meta.items():
                    if k in ("vector", "text", "id"):
                        continue
                    val_str = "" if v is None else str(v)
                    if k in known:
                        # 截断超过 Schema 定义 max_length 的值，避免 MilvusException code=1100
                        max_len = known[k]
                        if len(val_str) > max_len:
                            logger.warning(
                                f"字段 '{k}' 值长度 {len(val_str)} 超过 max_length={max_len}，已截断"
                            )
                            record[k] = val_str[:max_len]
                        else:
                            record[k] = val_str
                    else:
                        extra[k] = val_str
            # enable_dynamic_field=False 的显式 Schema 要求所有字段都必须提供值，
            # 元数据中缺失的字段统一补空字符串
            for field_name in known:
                if field_name not in record:
                    record[field_name] = ""
            record["extra_fields"] = _json.dumps(extra, ensure_ascii=False) if extra else ""
            data.append(record)

        # ── 最终兜底：对 data 中所有 VARCHAR 字段做统一截断扫描 ──
        #   覆盖 text (65535)、extra_fields (65535) 以及 _SCALAR_FIELD_LENGTHS
        #   中定义的所有字段，杜绝任何字段因代码路径遗漏而绕过截断。
        all_field_limits = dict(known)
        all_field_limits["text"] = 65535
        all_field_limits["extra_fields"] = 65535

        truncated_fields = set()
        for record in data:
            for field_name, max_len in all_field_limits.items():
                val = record.get(field_name, "")
                if isinstance(val, str) and len(val) > max_len:
                    truncated_fields.add(field_name)
                    record[field_name] = val[:max_len]
        if truncated_fields:
            logger.warning(
                f"最终截断扫描: {len(truncated_fields)} 个字段超限已截断 → "
                f"{', '.join(sorted(truncated_fields))}"
            )

        # pymilvus 2.6.x + Milvus Lite: 插入时可能因 gRPC 缓存不一致报
        # "collection not found"，捕获后分三级重试：
        #   1) 重建 client + collection
        #   2) 重启 milvus-server + 重建 client + collection
        import time as _time
        import os as _os
        max_retries = 3
        for attempt in range(max_retries):
            try:
                self._client.insert(
                    collection_name=self._collection_name,
                    data=data,
                    timeout=120,
                )
                return
            except Exception as e:
                err_str = str(e)
                if attempt < max_retries - 1 and "can't find collection" in err_str:
                    if attempt == 0:
                        # 一级重试：重建 client + collection
                        logger.warning(
                            f"Collection '{self._collection_name}' 未找到（缓存不一致），"
                            f"重建 client + collection 后重试 (attempt {attempt + 1}/{max_retries})"
                        )
                        from pymilvus import MilvusClient as _MilvusClient
                        self._client = _MilvusClient(uri=f"http://{self._host}:{self._port}")
                        self._ensure_collection()
                        _time.sleep(2.0)
                    else:
                        # 二级重试：重启 milvus-server 进程（清空服务端缓存）
                        logger.warning(
                            f"Collection '{self._collection_name}' 仍未找到（服务端缓存不一致），"
                            f"尝试重启 milvus-server 后重试 (attempt {attempt + 1}/{max_retries})"
                        )
                        _os.system("pkill -f milvus-server 2>/dev/null; sleep 2")
                        _os.system(
                            "nohup milvus-server --data /mnt/workspace/milvus_data "
                            "> /mnt/workspace/milvus_data/milvus.log 2>&1 &"
                        )
                        _time.sleep(5.0)
                        from pymilvus import MilvusClient as _MilvusClient
                        self._client = _MilvusClient(uri=f"http://{self._host}:{self._port}")
                        self._ensure_collection()
                        _time.sleep(2.0)
                else:
                    raise

    def similarity_search(self, query, k=4, **kwargs):
        """相似性搜索（MilvusClient）。

        从 extra_fields JSON 中恢复未在显式 Schema 中定义的元数据字段，
        保证返回的 Document.metadata 与写入时一致。
        """
        import json as _json
        from langchain_core.documents import Document as _Doc

        query_vector = self._embedding_fn.embed_query(query)
        expr = kwargs.pop("expr", None)
        ef = kwargs.pop("ef", None)
        kwargs.pop("search_params", None)

        search_params = {"metric_type": "COSINE", "params": {"nprobe": 16}}
        if ef:
            search_params["params"]["ef"] = ef

        results = self._client.search(
            collection_name=self._collection_name,
            data=[query_vector],
            limit=k,
            output_fields=["*"],
            filter=expr,
            search_params=search_params,
        )

        docs = []
        for result_list in results:
            for hit in result_list:
                entity = dict(hit.get("entity", hit))
                text = entity.pop("text", "")
                entity.pop("vector", None)
                entity.pop("id", None)
                entity.pop("distance", None)

                # 解析 extra_fields JSON 恢复动态元数据
                extra_str = entity.pop("extra_fields", "")
                if extra_str:
                    try:
                        entity.update(_json.loads(extra_str))
                    except _json.JSONDecodeError:
                        pass

                # 规范化所有字段为字符串
                for key in list(entity.keys()):
                    val = entity[key]
                    if val is None:
                        entity[key] = ""
                    elif not isinstance(val, str):
                        entity[key] = str(val)
                docs.append(_Doc(page_content=text, metadata=entity))
        return docs


class VectorStoreFactory:
    """向量数据库工厂类，根据配置创建相应的向量数据库实例"""

    @staticmethod
    def create_vector_store(embedding_provider: EmbeddingProvider):
        vector_store_type = settings.VECTOR_STORE_TYPE

        if vector_store_type == "milvus":
            logger.info("初始化 Milvus 向量数据库")
            return VectorStoreFactory._create_milvus_store(embedding_provider)

        elif vector_store_type == "chroma" and CHROMA_AVAILABLE:
            logger.info("初始化 Chroma 向量数据库")
            return VectorStoreFactory._create_chroma_store(embedding_provider)

        else:
            if CHROMA_AVAILABLE:
                logger.info("默认使用 Chroma 向量数据库")
                return VectorStoreFactory._create_chroma_store(embedding_provider)
            else:
                raise RuntimeError("没有可用的向量数据库，请安装 Chroma 依赖")

    @staticmethod
    def _create_milvus_store(embedding_provider: EmbeddingProvider):
        """创建 Milvus 向量数据库实例，自动检测 REST API v2 是否可用。
        
        优先使用 REST API v2（Milvus standalone v2.4+），
        不可用时回退到 pymilvus SDK（Milvus Lite v2.3.x）。
        """
        host = settings.MILVUS_HOST
        port = settings.MILVUS_PORT
        cn = settings.MILVUS_COLLECTION_NAME
        dim = settings.EMBEDDING_DIM

        use_rest = _check_milvus_rest_api(host, port)

        if use_rest:
            mode = "REST API v2"
            store_cls = MilvusRESTStore
        else:
            mode = "pymilvus SDK (gRPC，适用于 Milvus Lite)"
            store_cls = MilvusSDKStore

        logger.info(f"Milvus 通信模式: {mode}")

        try:
            store = store_cls(
                embedding_fn=embedding_provider,
                embedding_dim=dim,
                host=host,
                port=port,
                collection_name=cn,
            )
            logger.info(f"成功初始化 Milvus 向量数据库: {cn}")
            return store
        except Exception as e:
            logger.error(f"初始化 Milvus 向量数据库失败 ({mode}): {e}")
            raise e

    @staticmethod
    def _create_chroma_store(embedding_provider: EmbeddingProvider):
        """创建 Chroma 向量数据库实例"""
        try:
            import os
            if not os.path.exists(settings.CHROMA_PERSIST_DIRECTORY):
                os.makedirs(settings.CHROMA_PERSIST_DIRECTORY, exist_ok=True)

            vector_store = Chroma(
                collection_name=settings.CHROMA_COLLECTION_NAME,
                embedding_function=embedding_provider.get_embedding(),
                persist_directory=settings.CHROMA_PERSIST_DIRECTORY,
            )
            logger.info("成功初始化 Chroma 向量数据库")
            return vector_store
        except Exception as e:
            logger.error(f"初始化 Chroma 向量数据库失败: {e}")
            raise e
