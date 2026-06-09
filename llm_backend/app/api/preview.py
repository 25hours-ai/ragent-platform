"""
PDF/Markdown 预览 API
用于前端展示 MinerU 解析效果对比
"""

import time
import hashlib
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, UploadFile, File, HTTPException, Query
from fastapi.responses import JSONResponse, FileResponse, StreamingResponse
from pydantic import BaseModel

from app.core.logger import get_logger
from app.core.sse import format_sse_data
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
    detection_info: str = ""
    parse_method: str = "mineru"  # "pymupdf" | "mineru"
    markdown_filename: str = ""  # 缓存的完整 markdown 文件名，用于下载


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

        # 左侧：基础解析（原始文本）
        import fitz
        doc = fitz.open(str(temp_pdf_path))
        total_pages = doc.page_count
        original_text_parts = []

        for page_num in range(total_pages):
            page = doc[page_num]
            text = page.get_text()
            original_text_parts.append(f"[Page {page_num + 1}]\n{text}")

        original_text = "\n\n---\n\n".join(original_text_parts)
        original_stats = {
            "page_count": total_pages,
            "preview_pages": total_pages,
            "total_chars": len(original_text),
            "is_scanned": is_scanned
        }
        doc.close()

        # 右侧：根据 PDF 类型选择解析方式
        # 原生 PDF → PyMuPDF 结构化解析（标题、段落、表格）
        # 扫描件 → MinerU OCR
        mineru_available = is_mineru_available()
        full_md_content = ""  # 完整 markdown（用于缓存下载）
        parsed_text = ""      # 预览用（截断）
        parsed_stats = {}
        parse_method = "pymupdf"
        md_cache_filename = ""

        if is_scanned:
            # 扫描件使用 MinerU OCR
            parse_method = "mineru"
            mineru_result = None
            if mineru_available:
                parser = get_mineru_parser()
                mineru_result = parser.parse_pdf(str(temp_pdf_path))

            if mineru_result and mineru_result.success:
                full_md_content = mineru_result.markdown_content
                parsed_text = full_md_content
                parsed_stats = {
                    "page_count": mineru_result.page_count,
                    "table_count": mineru_result.table_count,
                    "image_count": mineru_result.image_count,
                    "total_chars": len(full_md_content)
                }
            else:
                parsed_stats = {"page_count": 0, "table_count": 0, "image_count": 0, "total_chars": 0}
        else:
            # 原生 PDF 使用 PyMuPDF 结构化解析
            parse_method = "pymupdf"
            from app.rag.mineru_parser import _parse_with_pymupdf
            md_result = _parse_with_pymupdf(str(temp_pdf_path), PREVIEW_CACHE_DIR, time.time())

            if md_result.success:
                full_md_content = md_result.markdown_content
                parsed_text = full_md_content
                parsed_stats = {
                    "page_count": md_result.page_count,
                    "table_count": md_result.table_count,
                    "image_count": md_result.image_count,
                    "total_chars": len(full_md_content)
                }
            else:
                parsed_stats = {"page_count": total_pages, "table_count": 0, "image_count": 0, "total_chars": 0}

        # 保存完整 markdown 到缓存目录（供下载）
        if full_md_content:
            pdf_stem = Path(file.filename).stem
            md_cache_filename = f"{pdf_stem}_{file_hash}.md"
            md_cache_path = MARKDOWN_CACHE_DIR / md_cache_filename
            with open(md_cache_path, "w", encoding="utf-8") as f:
                f.write(full_md_content)

        # 计算改进
        improvement = ""
        parsed_total = parsed_stats.get("total_chars", 0)
        if parsed_total > 0 and original_stats["total_chars"] > 0:
            char_ratio = parsed_total / original_stats["total_chars"]
            method_label = "MinerU" if parse_method == "mineru" else "PyMuPDF 结构化"
            improvement = f"{method_label} 提取内容字数: {parsed_total} vs 原始: {original_stats['total_chars']} (比例: {char_ratio:.2f})"
            if parsed_stats.get("table_count", 0) > 0:
                improvement += f"\n检测到 {parsed_stats['table_count']} 个表格结构"
            if parsed_stats.get("image_count", 0) > 0:
                improvement += f"\n检测到 {parsed_stats['image_count']} 个图片"
        elif is_scanned and not mineru_available:
            improvement = "⚠️ 检测为扫描件，但 MinerU 不可用。请安装: pip install magic-pdf[full]"

        return CompareResponse(
            success=True,
            filename=file.filename,
            original_text=original_text,
            mineru_text=parsed_text,
            original_stats=original_stats,
            mineru_stats=parsed_stats,
            improvement=improvement,
            detection_info=detection_info,
            parse_method=parse_method,
            markdown_filename=md_cache_filename
        )
        
    except Exception as e:
        logger.error(f"对比解析失败: {e}")
        raise HTTPException(status_code=500, detail=f"对比解析失败: {str(e)}")
    finally:
        if temp_pdf_path.exists():
            temp_pdf_path.unlink()


@router.post("/compare-stream")
async def compare_stream(
    file: UploadFile = File(...)
):
    """
    流式对比解析：先返回原始文本，再逐步返回结构化解析结果
    使用 SSE (Server-Sent Events) 实现渐进式加载
    """
    if not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="仅支持 PDF 文件")

    file_hash = hashlib.md5(f"{file.filename}{time.time()}".encode()).hexdigest()[:8]
    temp_pdf_path = PREVIEW_CACHE_DIR / f"stream_{file_hash}.pdf"

    content = await file.read()
    with open(temp_pdf_path, "wb") as f:
        f.write(content)

    async def generate():
        try:
            # Step 1: 检测 PDF 类型
            is_scanned, detection_info = detect_if_scanned(str(temp_pdf_path))
            yield format_sse_data({"type": "status", "message": detection_info})

            # Step 2: 基础解析（立即返回）
            import fitz
            doc = fitz.open(str(temp_pdf_path))
            total_pages = doc.page_count
            original_text_parts = []

            for page_num in range(total_pages):
                page = doc[page_num]
                text = page.get_text()
                original_text_parts.append(f"[Page {page_num + 1}]\n{text}")

            original_text = "\n\n---\n\n".join(original_text_parts)
            original_stats = {
                "page_count": total_pages,
                "preview_pages": total_pages,
                "total_chars": len(original_text),
                "is_scanned": is_scanned
            }
            doc.close()

            yield format_sse_data({
                "type": "raw_text",
                "text": original_text,
                "stats": original_stats,
                "detection_info": detection_info
            })

            # Step 3: 结构化解析（耗时操作）
            mineru_available = is_mineru_available()
            full_md_content = ""
            parsed_stats = {}
            parse_method = "pymupdf"
            md_cache_filename = ""

            if is_scanned:
                parse_method = "mineru"
                yield format_sse_data({"type": "status", "message": "正在结构化解析..."})

                mineru_result = None
                if mineru_available:
                    parser = get_mineru_parser()
                    mineru_result = parser.parse_pdf(str(temp_pdf_path))

                if mineru_result and mineru_result.success:
                    full_md_content = mineru_result.markdown_content
                    parsed_stats = {
                        "page_count": mineru_result.page_count,
                        "table_count": mineru_result.table_count,
                        "image_count": mineru_result.image_count,
                        "total_chars": len(full_md_content)
                    }
                else:
                    parsed_stats = {"page_count": 0, "table_count": 0, "image_count": 0, "total_chars": 0}
            else:
                parse_method = "pymupdf"
                yield format_sse_data({"type": "status", "message": "正在结构化解析..."})

                from app.rag.mineru_parser import _parse_with_pymupdf
                md_result = _parse_with_pymupdf(str(temp_pdf_path), PREVIEW_CACHE_DIR, time.time())

                if md_result.success:
                    full_md_content = md_result.markdown_content
                    parsed_stats = {
                        "page_count": md_result.page_count,
                        "table_count": md_result.table_count,
                        "image_count": md_result.image_count,
                        "total_chars": len(full_md_content)
                    }
                else:
                    parsed_stats = {"page_count": total_pages, "table_count": 0, "image_count": 0, "total_chars": 0}

            # 保存完整 markdown 到缓存
            if full_md_content:
                pdf_stem = Path(file.filename).stem
                md_cache_filename = f"{pdf_stem}_{file_hash}.md"
                md_cache_path = MARKDOWN_CACHE_DIR / md_cache_filename
                with open(md_cache_path, "w", encoding="utf-8") as f:
                    f.write(full_md_content)

            # 计算改进
            improvement = ""
            parsed_total = parsed_stats.get("total_chars", 0)
            if parsed_total > 0 and original_stats["total_chars"] > 0:
                char_ratio = parsed_total / original_stats["total_chars"]
                method_label = "MinerU" if parse_method == "mineru" else "PyMuPDF 结构化"
                improvement = f"{method_label} 提取内容字数: {parsed_total} vs 原始: {original_stats['total_chars']} (比例: {char_ratio:.2f})"
                if parsed_stats.get("table_count", 0) > 0:
                    improvement += f"\n检测到 {parsed_stats['table_count']} 个表格结构"
                if parsed_stats.get("image_count", 0) > 0:
                    improvement += f"\n检测到 {parsed_stats['image_count']} 个图片"
            elif is_scanned and not mineru_available:
                improvement = "⚠️ 检测为扫描件，但 MinerU 不可用。请安装: pip install magic-pdf[full]"

            # Step 4: 发送最终结果
            yield format_sse_data({
                "type": "parsed",
                "text": full_md_content,
                "stats": parsed_stats,
                "parse_method": parse_method,
                "improvement": improvement,
                "markdown_filename": md_cache_filename
            })

        except Exception as e:
            logger.error(f"流式对比解析失败: {e}")
            yield format_sse_data({"type": "error", "message": str(e)})
        finally:
            if temp_pdf_path.exists():
                temp_pdf_path.unlink()

    return StreamingResponse(generate(), media_type="text/event-stream")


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
