"""
PDF/Markdown 预览 API
用于前端展示 MinerU 解析效果对比
"""

import time
import hashlib
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, UploadFile, File, HTTPException, Query
from fastapi.responses import JSONResponse, FileResponse
from pydantic import BaseModel

from app.core.logger import get_logger
from app.rag.mineru_parser import (
    get_mineru_parser,
    is_mineru_available,
    parse_pdf_smart,
    detect_if_scanned,
    PREVIEW_CACHE_DIR,
    MARKDOWN_CACHE_DIR
)

logger = get_logger("api.preview")

router = APIRouter(prefix="/preview", tags=["预览"])


class ParseRequest(BaseModel):
    """解析请求"""
    filename: str
    use_mineru: bool = True


class ParseResponse(BaseModel):
    """解析响应"""
    success: bool
    filename: str
    markdown_content: str
    markdown_url: str
    statistics: dict
    parse_time: float
    mineru_available: bool
    error: Optional[str] = None


class CompareResponse(BaseModel):
    """对比响应"""
    success: bool
    filename: str
    original_text: str
    mineru_text: str
    original_stats: dict
    mineru_stats: dict
    improvement: str
    detection_info: str = ""  # 新增：扫描件检测信息


class SmartParseResponse(BaseModel):
    """智能解析响应"""
    success: bool
    filename: str
    markdown_content: str
    markdown_url: str
    statistics: dict
    parse_time: float
    parse_method: str  # "mineru" | "pymupdf"
    detection_info: str  # 检测结果说明
    mineru_available: bool
    error: Optional[str] = None


@router.post("/parse", response_model=ParseResponse)
async def parse_pdf_preview(
    file: UploadFile = File(...),
    use_mineru: bool = Query(True, description="是否使用 MinerU 解析")
):
    """
    解析 PDF 并返回 Markdown 结果
    
    用于前端预览 MinerU 解析效果
    """
    if not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="仅支持 PDF 文件")
    
    # 保存上传的文件
    file_hash = hashlib.md5(f"{file.filename}{time.time()}".encode()).hexdigest()[:8]
    temp_pdf_path = PREVIEW_CACHE_DIR / f"temp_{file_hash}.pdf"
    
    try:
        content = await file.read()
        with open(temp_pdf_path, "wb") as f:
            f.write(content)
        
        parser = get_mineru_parser()
        mineru_available = is_mineru_available()
        
        if use_mineru and mineru_available:
            result = parser.parse_pdf(str(temp_pdf_path))
            
            return ParseResponse(
                success=result.success,
                filename=file.filename,
                markdown_content=result.markdown_content,
                markdown_url=f"/api/preview/markdown/{Path(result.markdown_path).name}" if result.success else "",
                statistics={
                    "page_count": result.page_count,
                    "table_count": result.table_count,
                    "image_count": result.image_count,
                    "parse_time": result.parse_time,
                    "parser": "mineru"
                },
                parse_time=result.parse_time,
                mineru_available=True,
                error=result.error_message
            )
        else:
            # 使用基础解析
            from app.rag.mineru_parser import MineruParser
            basic_parser = MineruParser()
            result = basic_parser._parse_fallback(str(temp_pdf_path), "")
            
            return ParseResponse(
                success=True,
                filename=file.filename,
                markdown_content=result.get("content", ""),
                markdown_url="",
                statistics={
                    "page_count": result.get("page_count", 0),
                    "table_count": result.get("table_count", 0),
                    "image_count": result.get("image_count", 0),
                    "parser": "pymupdf"
                },
                parse_time=0,
                mineru_available=mineru_available,
                error=None if mineru_available else "MinerU 未安装，使用基础解析"
            )
            
    except Exception as e:
        logger.error(f"PDF 解析失败: {e}")
        raise HTTPException(status_code=500, detail=f"解析失败: {str(e)}")
    finally:
        # 清理临时文件
        if temp_pdf_path.exists():
            temp_pdf_path.unlink()


@router.post("/compare", response_model=CompareResponse)
async def compare_parsing(
    file: UploadFile = File(...)
):
    """
    对比原始解析 vs MinerU 解析效果
    
    返回两种方法的解析结果用于前端对比展示
    """
    if not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="仅支持 PDF 文件")
    
    # 保存上传的文件
    file_hash = hashlib.md5(f"{file.filename}{time.time()}".encode()).hexdigest()[:8]
    temp_pdf_path = PREVIEW_CACHE_DIR / f"compare_{file_hash}.pdf"
    
    try:
        content = await file.read()
        with open(temp_pdf_path, "wb") as f:
            f.write(content)
        
        # 先检测 PDF 类型
        is_scanned, detection_info = detect_if_scanned(str(temp_pdf_path))
        
        # 基础解析
        import fitz
        doc = fitz.open(str(temp_pdf_path))
        original_text_parts = []
        
        for page_num in range(min(10, doc.page_count)):  # 最多取前10页
            page = doc[page_num]
            text = page.get_text()
            original_text_parts.append(f"[Page {page_num + 1}]\n{text}")
        
        original_text = "\n\n---\n\n".join(original_text_parts)
        original_stats = {
            "page_count": doc.page_count,
            "preview_pages": min(10, doc.page_count),
            "total_chars": len(original_text),
            "is_scanned": is_scanned
        }
        doc.close()
        
        # MinerU 解析（如果可用）
        mineru_available = is_mineru_available()
        mineru_result = None
        
        if mineru_available:
            parser = get_mineru_parser()
            mineru_result = parser.parse_pdf(str(temp_pdf_path))
        
        mineru_text = mineru_result.markdown_content[:5000] if mineru_result and mineru_result.success else ""
        mineru_stats = {
            "page_count": mineru_result.page_count if mineru_result else 0,
            "table_count": mineru_result.table_count if mineru_result else 0,
            "image_count": mineru_result.image_count if mineru_result else 0,
            "total_chars": len(mineru_result.markdown_content) if mineru_result and mineru_result.success else 0
        }
        
        # 计算改进
        improvement = ""
        if mineru_result and mineru_result.success and original_stats["total_chars"] > 0:
            char_ratio = len(mineru_result.markdown_content) / original_stats["total_chars"]
            improvement = f"MinerU 提取内容字数: {len(mineru_result.markdown_content)} vs 原始: {original_stats['total_chars']} (比例: {char_ratio:.2f})"
            if mineru_result.table_count > 0:
                improvement += f"\n检测到 {mineru_result.table_count} 个表格结构"
            if mineru_result.image_count > 0:
                improvement += f"\n检测到 {mineru_result.image_count} 个图片"
        elif is_scanned:
            improvement = f"⚠️ 检测为扫描件，但 MinerU 不可用。请安装: pip install magic-pdf[full]"
        
        return CompareResponse(
            success=True,
            filename=file.filename,
            original_text=original_text[:5000],  # 限制长度
            mineru_text=mineru_text,
            original_stats=original_stats,
            mineru_stats=mineru_stats,
            improvement=improvement,
            detection_info=detection_info
        )
        
    except Exception as e:
        logger.error(f"对比解析失败: {e}")
        raise HTTPException(status_code=500, detail=f"对比解析失败: {str(e)}")
    finally:
        if temp_pdf_path.exists():
            temp_pdf_path.unlink()


@router.get("/markdown/{filename}")
async def get_markdown_file(filename: str):
    """
    获取已解析的 Markdown 文件
    """
    md_file = MARKDOWN_CACHE_DIR / filename
    
    if not md_file.exists():
        raise HTTPException(status_code=404, detail="Markdown 文件不存在")
    
    return FileResponse(
        path=md_file,
        media_type="text/markdown",
        filename=filename
    )


@router.get("/status")
async def get_mineru_status():
    """
    获取 MinerU 解析服务状态
    """
    available = is_mineru_available()
    
    return {
        "available": available,
        "message": "MinerU 解析服务可用" if available else "MinerU 未安装，请运行: pip install magic-pdf[full]",
        "features": {
            "table_extraction": available,
            "formula_recognition": available,
            "ocr": available,
            "markdown_conversion": True
        },
        "parsing_strategy": {
            "native_pdf": "PyMuPDF (快速，直接提取文字)",
            "scanned_pdf": "MinerU OCR (精确，保留表格/公式结构)"
        }
    }


@router.post("/smart-parse", response_model=SmartParseResponse)
async def smart_parse_pdf(
    file: UploadFile = File(...),
    force_method: str = Query(None, description="强制解析方式: mineru/pymupdf/auto(默认)")
):
    """
    智能 PDF 解析：自动检测 PDF 类型并选择最佳解析方式
    
    - 扫描件（无文字层）→ MinerU OCR
    - 原生 PDF（有文字层）→ PyMuPDF 直接提取
    
    更快、更准！
    """
    if not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="仅支持 PDF 文件")
    
    # 保存上传的文件
    file_hash = hashlib.md5(f"{file.filename}{time.time()}".encode()).hexdigest()[:8]
    temp_pdf_path = PREVIEW_CACHE_DIR / f"smart_{file_hash}.pdf"
    
    try:
        content = await file.read()
        with open(temp_pdf_path, "wb") as f:
            f.write(content)
        
        mineru_available = is_mineru_available()
        
        # 使用智能解析
        result = parse_pdf_smart(
            str(temp_pdf_path),
            force_method=force_method
        )
        
        # 检测信息
        _, detection_info = detect_if_scanned(str(temp_pdf_path))
        if force_method:
            detection_info = f"[{force_method.upper()}] " + detection_info
        
        return SmartParseResponse(
            success=result.success,
            filename=file.filename,
            markdown_content=result.markdown_content,
            markdown_url=f"/api/preview/markdown/{Path(result.markdown_path).name}" if result.success else "",
            statistics={
                "page_count": result.page_count,
                "table_count": result.table_count,
                "image_count": result.image_count,
                "parse_time": result.parse_time,
            },
            parse_time=result.parse_time,
            parse_method=result.parse_method,
            detection_info=detection_info,
            mineru_available=mineru_available,
            error=result.error_message
        )
        
    except Exception as e:
        logger.error(f"智能解析失败: {e}")
        raise HTTPException(status_code=500, detail=f"解析失败: {str(e)}")
    finally:
        if temp_pdf_path.exists():
            temp_pdf_path.unlink()


@router.post("/detect", response_model=dict)
async def detect_pdf_type(
    file: UploadFile = File(...)
):
    """
    检测 PDF 类型（扫描件 vs 原生）
    
    在解析前调用，了解应该使用哪种解析方式
    """
    if not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="仅支持 PDF 文件")
    
    # 保存上传的文件
    file_hash = hashlib.md5(f"{file.filename}{time.time()}".encode()).hexdigest()[:8]
    temp_pdf_path = PREVIEW_CACHE_DIR / f"detect_{file_hash}.pdf"
    
    try:
        content = await file.read()
        with open(temp_pdf_path, "wb") as f:
            f.write(content)
        
        is_scanned, detection_info = detect_if_scanned(str(temp_pdf_path))
        recommended_method = "mineru" if is_scanned else "pymupdf"
        
        return {
            "success": True,
            "filename": file.filename,
            "is_scanned": is_scanned,
            "pdf_type": "扫描件 (需要 OCR)" if is_scanned else "原生 PDF",
            "recommended_method": recommended_method,
            "detection_info": detection_info,
            "mineru_available": is_mineru_available(),
            "recommendation": {
                "mineru": "表格/公式识别好，适合复杂文档，但速度较慢",
                "pymupdf": "速度极快，适合纯文字文档"
            }
        }
        
    except Exception as e:
        logger.error(f"PDF 检测失败: {e}")
        raise HTTPException(status_code=500, detail=f"检测失败: {str(e)}")
    finally:
        if temp_pdf_path.exists():
            temp_pdf_path.unlink()


@router.get("/statistics/{pdf_filename}")
async def get_pdf_statistics(pdf_filename: str):
    """
    获取 PDF 文件统计信息
    
    用于在解析前预览 PDF 基本信息
    """
    # 查找 PDF 文件
    possible_paths = [
        Path("uploads") / pdf_filename,
        Path("dataset/pdf") / pdf_filename,
        Path("preview_cache") / pdf_filename,
    ]
    
    pdf_path = None
    for path in possible_paths:
        if path.exists():
            pdf_path = path
            break
    
    if pdf_path is None:
        raise HTTPException(status_code=404, detail="PDF 文件不存在")
    
    parser = get_mineru_parser()
    stats = parser.get_parse_statistics(str(pdf_path))
    
    return {
        "success": True,
        "filename": pdf_filename,
        "statistics": stats
    }
