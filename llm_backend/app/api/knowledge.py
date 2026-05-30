from pathlib import Path
from typing import Optional

from fastapi import APIRouter, File, HTTPException, Query, UploadFile
from fastapi.responses import JSONResponse

from app.core.logger import get_logger
from app.rag.document_io import UPLOADS_DIR
from app.rag.retriever import Retriever
from app.services.indexing_service import IndexingService

logger = get_logger("api.knowledge")

router = APIRouter()

_indexing_service: Optional[IndexingService] = None
_retriever: Optional[Retriever] = None


def _get_indexing_service() -> IndexingService:
    global _indexing_service, _retriever
    if _indexing_service is None:
        _retriever = Retriever()
        _indexing_service = IndexingService(retriever=_retriever)
    return _indexing_service


def _get_retriever() -> Retriever:
    global _retriever
    if _retriever is None:
        _retriever = Retriever()
    return _retriever


@router.post("/upload")
async def upload_document(file: UploadFile = File(...)):
    """上传并索引文档（唯一上传入口）。"""
    try:
        result = await _get_indexing_service().process_upload(file)
        return JSONResponse(
            status_code=200,
            content={
                "code": 200,
                "message": f"Upload successful, processed {result['chunks']} chunks",
                "filename": result["filename"],
                "chunks": result["chunks"],
            },
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Upload failed: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="Failed to process document")


@router.post("/sync")
async def sync_knowledge():
    """手动触发同步（待实现目录批量入库）。"""
    try:
        r = _get_retriever()
        if not hasattr(r, "ingest_from_pdf_dir"):
            raise HTTPException(
                status_code=501,
                detail="批量同步尚未实现，请使用 POST /api/knowledge/upload",
            )
        r.ingest_from_pdf_dir()
        return {"code": 200, "message": "Sync completed"}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Sync failed: {e}")
        raise HTTPException(status_code=500, detail="Sync failed")


@router.get("/list")
async def list_documents(
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=100),
):
    try:
        UPLOADS_DIR.mkdir(parents=True, exist_ok=True)
        files = [f for f in UPLOADS_DIR.iterdir() if f.is_file()]
        total = len(files)
        start_idx = (page - 1) * page_size
        paginated_files = files[start_idx : start_idx + page_size]

        documents = []
        for file in paginated_files:
            stat = file.stat()
            documents.append(
                {
                    "filename": file.name,
                    "size": stat.st_size,
                    "modified_time": stat.st_mtime,
                    "extension": file.suffix,
                }
            )

        return {
            "code": 200,
            "message": "success",
            "data": {
                "documents": documents,
                "total": total,
                "page": page,
                "page_size": page_size,
                "total_pages": (total + page_size - 1) // page_size,
            },
        }
    except Exception as e:
        logger.error(f"Failed to list documents: {e}")
        raise HTTPException(status_code=500, detail="Failed to list documents")


@router.get("/search")
async def search_documents(keyword: str = Query(...)):
    try:
        UPLOADS_DIR.mkdir(parents=True, exist_ok=True)
        matched_files = []
        for f in UPLOADS_DIR.iterdir():
            if f.is_file() and keyword.lower() in f.name.lower():
                stat = f.stat()
                matched_files.append(
                    {
                        "filename": f.name,
                        "size": stat.st_size,
                        "modified_time": stat.st_mtime,
                        "extension": f.suffix,
                    }
                )

        return {
            "code": 200,
            "message": "success",
            "data": {"documents": matched_files, "total": len(matched_files)},
        }
    except Exception as e:
        logger.error(f"Failed to search documents: {e}")
        raise HTTPException(status_code=500, detail="Failed to search documents")


@router.delete("/{filename}")
async def delete_document(filename: str):
    try:
        file_path = UPLOADS_DIR / filename
        if not file_path.exists() or not file_path.is_file():
            raise HTTPException(status_code=404, detail="Document not found")

        file_path.unlink()
        # TODO: 从向量库按 metadata.source 删除

        logger.info(f"Deleted document: {filename}")
        return {"code": 200, "message": f"Document {filename} deleted successfully"}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to delete document {filename}: {e}")
        raise HTTPException(status_code=500, detail="Failed to delete document")


@router.put("/{filename}")
async def update_document(filename: str, file: UploadFile = File(...)):
    try:
        from app.rag.document_io import save_document_file

        file_path = UPLOADS_DIR / filename
        if not file_path.exists() or not file_path.is_file():
            raise HTTPException(status_code=404, detail="Document not found")

        if not save_document_file(file, file_path):
            raise HTTPException(status_code=500, detail="Failed to save file")

        result = await _get_indexing_service().index_file_path(
            file_path, original_filename=filename
        )

        return JSONResponse(
            status_code=200,
            content={
                "code": 200,
                "message": f"Document {filename} updated successfully",
                "filename": filename,
                "chunks": result.get("chunks"),
            },
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to update document {filename}: {e}")
        raise HTTPException(status_code=500, detail="Failed to update document")


@router.get("/vectorized")
async def list_vectorized_documents(
    limit: int = Query(100, ge=1, le=1000),
):
    try:
        documents = _get_retriever().vector_store.get_all_documents(limit=limit)
        return {
            "code": 200,
            "message": "success",
            "data": {"documents": documents, "total": len(documents)},
        }
    except Exception as e:
        logger.error(f"Failed to list vectorized documents: {e}")
        raise HTTPException(status_code=500, detail="Failed to list vectorized documents")
