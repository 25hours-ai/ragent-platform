from pathlib import Path
from typing import Any, Dict, List, Optional

from fastapi import UploadFile
from langchain_core.documents import Document

from app.core.logger import get_logger
from app.rag.document_io import (
    ALLOWED_EXTENSIONS,
    UPLOADS_DIR,
    load_document,
    save_document_file,
)
from app.rag.metadata_enhancer import MetadataEnhancer
from app.rag.retriever import Retriever
from app.rag.splitter import split_documents

logger = get_logger("services.indexing_service")


class IndexingService:
    """统一文档索引：保存 → 解析 → 切片 → 写入向量库。

    PDF 文件优先使用 MinerU 解析（保留表格/公式/章节结构），
    非 PDF 文件沿用原有 document_io 加载器。
    """

    def __init__(self, retriever: Optional[Retriever] = None):
        self.retriever = retriever or Retriever()
        self.metadata_enhancer = MetadataEnhancer()

    # ------------------------------------------------------------------
    # 公开接口
    # ------------------------------------------------------------------

    async def process_upload(self, file: UploadFile) -> Dict[str, Any]:
        if not file.filename:
            raise ValueError("文件名不能为空")

        file_extension = Path(file.filename).suffix.lower()
        if file_extension not in ALLOWED_EXTENSIONS:
            raise ValueError(
                f"不支持的文件类型: {file_extension}. "
                f"支持: {', '.join(sorted(ALLOWED_EXTENSIONS))}"
            )

        UPLOADS_DIR.mkdir(parents=True, exist_ok=True)
        file_path = UPLOADS_DIR / file.filename

        if not save_document_file(file, file_path):
            raise RuntimeError("保存文件失败")

        return await self.index_file_path(file_path, original_filename=file.filename)

    async def process_file(self, file_info: Dict[str, Any]) -> Dict[str, Any]:
        """兼容旧调用：根据已保存路径执行索引。"""
        path = file_info.get("path")
        if not path:
            raise ValueError("file_info 缺少 path 字段")
        file_path = Path(path)
        original_name = file_info.get("original_name") or file_path.name
        return await self.index_file_path(file_path, original_filename=original_name)

    async def index_file_path(
        self,
        file_path: Path,
        original_filename: Optional[str] = None,
    ) -> Dict[str, Any]:
        file_path = Path(file_path)
        name = original_filename or file_path.name
        file_extension = file_path.suffix.lower()

        # Step 1: 加载文档 — PDF 走 MinerU，其他走原有加载器
        if file_extension == ".pdf":
            documents = self._load_pdf_with_mineru(file_path, name)
        else:
            documents = load_document(file_path, file_extension)

        if not documents:
            raise RuntimeError("无法加载文档内容")

        # Step 2: 补充基础元数据
        for doc in documents:
            doc.metadata.setdefault("source", str(file_path).replace("\\", "/"))
            doc.metadata.setdefault("filename", name)
            doc.metadata.setdefault("file_name", name)
            doc.metadata.setdefault("file_type", file_extension.lstrip("."))

        # Step 3: 元数据增强（公司名、章节层级、内容类型）
        documents = self.metadata_enhancer.batch_enhance_metadata(documents)

        # Step 4: 切片
        split_docs = split_documents(documents)
        if not split_docs:
            raise RuntimeError("文档切片失败")

        # Step 5: 写入向量库
        self.retriever.vector_store.add_documents(split_docs)
        logger.info(f"Indexed {name}: {len(split_docs)} chunks")

        return {
            "filename": name,
            "path": str(file_path).replace("\\", "/"),
            "chunks": len(split_docs),
            "status": "indexed",
        }

    # ------------------------------------------------------------------
    # 内部方法
    # ------------------------------------------------------------------

    def _load_pdf_with_mineru(self, file_path: Path, filename: str) -> List[Document]:
        """使用 MinerU 解析 PDF，保留表格/公式/章节结构。

        如果 MinerU 不可用则回退到原有 PyPDFLoader + OCR 路径。
        """
        try:
            from app.rag.mineru_parser import parse_pdf_smart

            result = parse_pdf_smart(str(file_path), lang="zh")

            if not result.success or not result.markdown_content:
                logger.warning(
                    f"MinerU 解析失败 ({result.error_message})，回退到 PyPDFLoader"
                )
                return load_document(file_path, ".pdf")

            logger.info(
                f"MinerU 解析成功: {filename} — "
                f"{result.page_count} 页, {result.table_count} 表格, "
                f"{result.image_count} 图片, 耗时 {result.parse_time:.1f}s, "
                f"方式: {result.parse_method}"
            )

            # 将 Markdown 按页标题拆分为 Document 列表
            documents = self._markdown_to_documents(
                result.markdown_content,
                source=str(file_path).replace("\\", "/"),
                filename=filename,
                page_count=result.page_count,
                table_count=result.table_count,
                parse_method=result.parse_method,
            )
            return documents

        except ImportError:
            logger.warning("MinerU 未安装，回退到 PyPDFLoader")
            return load_document(file_path, ".pdf")
        except Exception as e:
            logger.error(f"MinerU 解析异常: {e}，回退到 PyPDFLoader")
            return load_document(file_path, ".pdf")

    @staticmethod
    def _markdown_to_documents(
        markdown: str,
        source: str,
        filename: str,
        page_count: int,
        table_count: int,
        parse_method: str,
    ) -> List[Document]:
        """将 MinerU 输出的 Markdown 按页标题拆分为 Document 列表。

        MinerU 输出格式示例:
            ## 第 1 页
            <content>
            ---
            ## 第 2 页
            <content>
        """
        documents: List[Document] = []

        # 按页分隔符拆分
        pages = markdown.split("## 第 ")
        for i, page in enumerate(pages):
            text = page.strip()
            if not text:
                continue

            # 去掉行首的页码标题（"1 页\n" 部分），保留正文
            first_newline = text.find("\n")
            if first_newline != -1 and text[:first_newline].strip().endswith("页"):
                text = text[first_newline + 1:].strip()

            if not text:
                continue

            doc = Document(
                page_content=text,
                metadata={
                    "source": source,
                    "filename": filename,
                    "file_name": filename,
                    "file_type": "pdf",
                    "page": i,
                    "total_pages": page_count,
                    "table_count": table_count,
                    "parse_method": parse_method,
                },
            )
            documents.append(doc)

        # 如果按页拆分失败（没有 "## 第" 标题），把整个 Markdown 作为一个 Document
        if not documents:
            documents.append(
                Document(
                    page_content=markdown,
                    metadata={
                        "source": source,
                        "filename": filename,
                        "file_name": filename,
                        "file_type": "pdf",
                        "total_pages": page_count,
                        "table_count": table_count,
                        "parse_method": parse_method,
                    },
                )
            )

        return documents
