"""
Neo4j 客户端封装 — 连接池管理、重试逻辑、事务支持

用于：
- 知识图谱 CRUD 操作
- 图谱查询（实体搜索、关系遍历、子图提取）
- 统计与维护

使用方式:
    from app.rag.neo4j_client import Neo4jClient

    async with Neo4jClient() as client:
        result = await client.run_query("MATCH (n) RETURN n LIMIT 10")
"""

import asyncio
import functools
from typing import Any, Optional

from neo4j import GraphDatabase, Session, Driver
from neo4j.exceptions import (
    ServiceUnavailable,
    SessionExpired,
    TransientError,
)

from app.core.config import settings
from app.core.logger import get_logger

logger = get_logger("rag.neo4j_client")


# ============================================================================
# 重试装饰器
# ============================================================================
def _retry_on_transient(max_retries: int = 3, base_delay: float = 0.5):
    """对 Neo4j 瞬时错误自动重试"""
    def decorator(func):
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            last_error = None
            for attempt in range(1, max_retries + 1):
                try:
                    return func(*args, **kwargs)
                except (ServiceUnavailable, SessionExpired, TransientError) as e:
                    last_error = e
                    if attempt < max_retries:
                        delay = base_delay * (2 ** (attempt - 1))
                        logger.warning(
                            f"Neo4j 瞬时错误 (尝试 {attempt}/{max_retries}), {delay}s 后重试: {e}"
                        )
                        import time
                        time.sleep(delay)
                    else:
                        raise
            raise last_error
        return wrapper
    return decorator


# ============================================================================
# Neo4jClient
# ============================================================================
class Neo4jClient:
    """Neo4j 客户端封装，管理连接池并提供查询方法"""

    def __init__(
        self,
        uri: Optional[str] = None,
        user: Optional[str] = None,
        password: Optional[str] = None,
        database: Optional[str] = None,
    ):
        self._uri = uri or settings.NEO4J_URI
        self._user = user or settings.NEO4J_USER
        self._password = password or settings.NEO4J_PASSWORD
        self._database = database or settings.NEO4J_DATABASE
        self._driver: Optional[Driver] = None

    # ------ 生命周期 ------

    @property
    def driver(self) -> Driver:
        if self._driver is None:
            self._driver = GraphDatabase.driver(
                self._uri,
                auth=(self._user, self._password),
                encrypted=False,
                max_connection_lifetime=3600,
                max_connection_pool_size=10,
                connection_acquisition_timeout=30,
            )
        return self._driver

    def _get_session(self, **kwargs) -> Session:
        return self.driver.session(database=self._database, **kwargs)

    def close(self):
        if self._driver is not None:
            self._driver.close()
            self._driver = None
            logger.info("Neo4j 连接已关闭")

    # Context manager 支持
    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.close()

    async def __aenter__(self):
        return self

    async def __aexit__(self, *args):
        self.close()

    # ------ 核心查询 ------

    @_retry_on_transient(max_retries=3)
    def run_query(self, cypher: str, params: Optional[dict] = None) -> list[dict]:
        """执行 Cypher 查询并返回记录列表（同步方式方便集成）"""
        with self._get_session() as session:
            result = session.run(cypher, parameters=params or {})
            return [dict(record) for record in result]

    def _run_write(self, cypher: str, params: Optional[dict] = None) -> dict:
        """执行写入 Cypher，返回 summary 计数"""
        with self._get_session(default_access_mode="WRITE") as session:
            result = session.run(cypher, parameters=params or {})
            summary = result.consume()
            return {
                "nodes_created": summary.counters.nodes_created,
                "nodes_deleted": summary.counters.nodes_deleted,
                "relationships_created": summary.counters.relationships_created,
                "relationships_deleted": summary.counters.relationships_deleted,
                "labels_added": summary.counters.labels_added,
            }

    # ------ 批量导入 ------

    def import_cypher_batch(self, statements: list[str]) -> dict:
        """
        批量导入 Cypher 语句

        返回: {"total": N, "success": N, "failed": N, "errors": [...]}
        """
        total = len(statements)
        success = 0
        errors = []

        with self._get_session() as session:
            for i, cypher in enumerate(statements):
                try:
                    session.run(cypher)
                    success += 1
                except Exception as e:
                    err_msg = str(e)
                    # 忽略常见的重复创建错误
                    if any(kw in err_msg.lower() for kw in [
                        "already exists",
                        "equivalent schema",
                        "constraint already",
                        "index already",
                    ]):
                        success += 1  # 算成功（数据已存在）
                    else:
                        errors.append({"index": i, "cypher": cypher[:120], "error": err_msg})

        logger.info(f"批量导入完成: {success}/{total} 成功, {len(errors)} 个错误")

        return {
            "total": total,
            "success": success,
            "failed": len(errors),
            "errors": errors[:10],  # 只返回前 10 条错误
        }

    # ------ 图谱查询 ------

    def get_stats(self) -> dict:
        """获取图谱统计信息"""
        queries = {
            "nodes": "MATCH (n) RETURN count(n) AS total",
            "relations": "MATCH ()-[r]->() RETURN count(r) AS total",
            "labels": "CALL db.labels() YIELD label RETURN collect(label) AS labels",
            "rel_types": "CALL db.relationshipTypes() YIELD relationshipType RETURN collect(relationshipType) AS types",
        }

        stats = {}
        for key, cypher in queries.items():
            try:
                result = self.run_query(cypher)
                if result:
                    stats[key] = result[0]
            except Exception as e:
                logger.warning(f"获取统计 {key} 失败: {e}")
                stats[key] = {"error": str(e)}

        return stats

    def get_entity_by_type(self, label: str, limit: int = 50, offset: int = 0) -> list[dict]:
        """按实体类型查询"""
        cypher = f"MATCH (n:`{label}`) RETURN n.name AS name, labels(n) AS labels SKIP $offset LIMIT $limit"
        return self.run_query(cypher, {"offset": offset, "limit": limit})

    def search_entities(self, keyword: str, limit: int = 20) -> list[dict]:
        """模糊搜索实体（按 name 属性）"""
        cypher = """
            MATCH (n)
            WHERE n.name CONTAINS $keyword
            RETURN n.name AS name, labels(n) AS labels
            LIMIT $limit
        """
        return self.run_query(cypher, {"keyword": keyword, "limit": limit})

    def get_company_subgraph(self, company_name: str, depth: int = 1) -> dict:
        """
        获取以指定公司为中心的 N-hop 子图

        返回: {"nodes": [...], "relations": [...]}
        """
        # 查询节点和关系
        # 注意: (c)-[r]-(n) 匹配任意方向的单跳关系，不加类型限制
        cypher = f"""
            MATCH (c:CompanyName {{name: $name}})
            OPTIONAL MATCH path = (c)-[r]-()
            RETURN c, path
            LIMIT 200
        """
        try:
            with self._get_session() as session:
                result = session.run(cypher, {"name": company_name})
                nodes_set = {}
                relations = []

                for record in result:
                    # 获取当前记录中的 c 节点和 path 对象
                    c_node = record.get("c")
                    path = record.get("path")

                    # 添加公司节点
                    if c_node:
                        c_id = c_node.element_id
                        if c_id not in nodes_set:
                            nodes_set[c_id] = {
                                "id": c_id,
                                "labels": list(c_node.labels),
                                "properties": dict(c_node._properties),
                            }

                    # 添加路径中的节点和关系
                    if path:
                        for node in path.nodes:
                            nid = node.element_id
                            if nid not in nodes_set:
                                nodes_set[nid] = {
                                    "id": nid,
                                    "labels": list(node.labels),
                                    "properties": dict(node._properties),
                                }
                        for rel in path.relationships:
                            relations.append({
                                "id": rel.element_id,
                                "type": rel.type,
                                "source": rel.start_node.element_id,
                                "target": rel.end_node.element_id,
                                "properties": dict(rel._properties),
                            })

                return {
                    "company": company_name,
                    "nodes": list(nodes_set.values()),
                    "relations": relations,
                    "total_nodes": len(nodes_set),
                    "total_relations": len(relations),
                }
        except Exception as e:
            logger.error(f"获取子图失败 ({company_name}): {e}", exc_info=True)
            return {
                "company": company_name,
                "nodes": [],
                "relations": [],
                "error": str(e),
            }

    def list_companies(self, limit: int = 50, offset: int = 0) -> list[str]:
        """列出所有公司名称"""
        cypher = """
            MATCH (n:CompanyName)
            RETURN n.name AS name
            ORDER BY n.name
            SKIP $offset LIMIT $limit
        """
        result = self.run_query(cypher, {"offset": offset, "limit": limit})
        return [r["name"] for r in result]

    def search_companies(self, keyword: str, limit: int = 50) -> list[str]:
        """按关键词搜索公司名称（仅搜索 CompanyName 标签）"""
        cypher = """
            MATCH (n:CompanyName)
            WHERE n.name CONTAINS $keyword
            RETURN n.name AS name
            ORDER BY n.name
            LIMIT $limit
        """
        result = self.run_query(cypher, {"keyword": keyword, "limit": limit})
        return [r["name"] for r in result]

    # ------ 数据清理 ------

    def delete_by_source(self, source: str = "prospectus") -> dict:
        """按 source 属性删除数据"""
        cypher = "MATCH (n {source: $source}) DETACH DELETE n"
        return self._run_write(cypher, {"source": source})

    def delete_by_company(self, company_name: str) -> dict:
        """删除指定公司及其关联关系"""
        cypher = """
            MATCH (c:CompanyName {name: $name})
            OPTIONAL MATCH (c)-[r]-(n)
            DETACH DELETE c, r, n
        """
        try:
            return self._run_write(cypher, {"name": company_name})
        except Exception as e:
            logger.error(f"删除公司 {company_name} 失败: {e}")
            return {"error": str(e)}

    def clear_all(self) -> dict:
        """清空全部数据（危险！需要二次确认）"""
        cypher = "MATCH (n) DETACH DELETE n"
        try:
            result = self._run_write(cypher)
            logger.warning(f"已清空所有 Neo4j 数据: {result}")
            return result
        except Exception as e:
            logger.error(f"清空数据库失败: {e}")
            return {"error": str(e)}


# ============================================================================
# 模块级单例（惰性初始化）
# ============================================================================
_client_instance: Optional[Neo4jClient] = None


def get_neo4j_client() -> Neo4jClient:
    """获取全局 Neo4jClient 单例"""
    global _client_instance
    if _client_instance is None:
        _client_instance = Neo4jClient()
        logger.info("Neo4jClient 单例已初始化")
    return _client_instance
