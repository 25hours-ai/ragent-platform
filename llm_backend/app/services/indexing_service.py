from pathlib import Path
from typing import Any, Dict, Optional

from fastapi import UploadFile

from app.core.logger import get_logger
from app.rag.document_io import (
    ALLOWED_EXTENSIONS,
    UPLOADS_DIR,
    load_document,
    save_document_file,
)
from app.rag.retriever import Retriever
from app.rag.splitter import split_documents

logger = get_logger("services.indexing_service")


class IndexingService:
    """统一文档索引：保存 → 解析 → 切片 → 写入向量库。"""

    def __init__(self, retriever: Optional[Retriever] = None):
        self.retriever = retriever or Retriever()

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

        documents = load_document(file_path, file_extension)
        if not documents:
            raise RuntimeError("无法加载文档内容")

        for doc in documents:
            doc.metadata.setdefault("source", str(file_path).replace("\\", "/"))
            doc.metadata.setdefault("filename", name)
            doc.metadata.setdefault("file_name", name)

        split_docs = split_documents(documents)
        if not split_docs:
            raise RuntimeError("文档切片失败")

        self.retriever.vector_store.add_documents(split_docs)
        logger.info(f"Indexed {name}: {len(split_docs)} chunks")

        return {
            "filename": name,
            "path": str(file_path).replace("\\", "/"),
            "chunks": len(split_docs),
            "status": "indexed",
        }
