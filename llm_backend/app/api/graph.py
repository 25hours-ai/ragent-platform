"""
知识图谱 API — 实体抽取、图谱查询、数据管理

端点概览:
    POST   /api/graph/extract       — 从文本抽取并导入图谱（⚠️ 消耗 token）
    POST   /api/graph/extract-file  — 从上传文件抽取并导入
    GET    /api/graph/stats         — 图谱统计
    GET    /api/graph/companies     — 公司列表/搜索
    GET    /api/graph/company/{name}— 公司详情+子图
    GET    /api/graph/entities/{label} — 按类型列出实体
    DELETE /api/graph/company/{name}   — 删除公司数据
"""

from typing import Optional

from fastapi import APIRouter, File, HTTPException, Query, UploadFile
from fastapi.responses import JSONResponse

from app.core.logger import get_logger
from app.services.neo4j_service import get_neo4j_service
from app.services.extraction_service import get_extraction_service

logger = get_logger("api.graph")

router = APIRouter()


# ============================================================================
# 懒加载单例
# ============================================================================
def _get_neo4j():
    return get_neo4j_service()


def _get_extraction():
    return get_extraction_service()


# ============================================================================
# 图谱统计
# ============================================================================

@router.get("/stats")
async def get_graph_stats():
    """获取知识图谱统计信息"""
    try:
        stats = _get_neo4j().get_statistics()
        return JSONResponse(
            status_code=200,
            content={
                "code": 200,
                "message": "success",
                "data": stats,
            },
        )
    except Exception as e:
        logger.error(f"获取图谱统计失败: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="Failed to get graph statistics")


# ============================================================================
# 公司查询
# ============================================================================

@router.get("/companies")
async def list_companies(
    keyword: Optional[str] = Query(None, description="搜索关键词（模糊匹配）"),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
):
    """列出/搜索公司名称"""
    try:
        result = _get_neo4j().search_companies(keyword=keyword, limit=limit, offset=offset)
        return JSONResponse(
            status_code=200,
            content={
                "code": 200,
                "message": "success",
                "data": result,
            },
        )
    except Exception as e:
        logger.error(f"查询公司失败: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="Failed to query companies")


@router.get("/company/{name}")
async def get_company_detail(name: str):
    """获取公司详情及关联子图"""
    try:
        result = _get_neo4j().get_company_detail(name)
        if not result.get("total_nodes"):
            raise HTTPException(status_code=404, detail=f"Company not found: {name}")

        return JSONResponse(
            status_code=200,
            content={
                "code": 200,
                "message": "success",
                "data": result,
            },
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"获取公司详情失败 ({name}): {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="Failed to get company detail")


# ============================================================================
# 实体查询
# ============================================================================

@router.get("/entities/{label}")
async def list_entities_by_type(
    label: str,
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
):
    """按实体类型列出（CompanyName, Sponsor, LawFirm 等）"""
    valid_labels = {
        "CompanyName", "StockCode",
        "LegalRepresentative", "ActualController", "Shareholder", "KeyExecutive",
        "Sponsor", "LawFirm", "AccountingFirm",
        "HistoricalCompany", "HoldingCompany", "Client", "Supplier", "Competitor",
        "Product", "RegisteredCapital",
    }
    if label not in valid_labels:
        raise HTTPException(status_code=400, detail=f"Invalid entity label: {label}. Valid: {sorted(valid_labels)}")

    try:
        result = _get_neo4j().list_entities_by_type(label, limit=limit, offset=offset)
        return JSONResponse(
            status_code=200,
            content={
                "code": 200,
                "message": "success",
                "data": result,
            },
        )
    except Exception as e:
        logger.error(f"列出实体失败 ({label}): {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="Failed to list entities")


# ============================================================================
# 文本抽取并导入（⚠️ 消耗 LLM Token）
# ============================================================================

@router.post("/extract")
async def extract_from_text(
    text: str = Query(..., description="待抽取的招股书文本"),
):
    """
    从文本抽取实体并导入知识图谱

    ⚠️ 注意：此接口调用 LLM (XiaomiMimo)，会消耗 token。
    建议先用小段文本测试。
    """
    try:
        if len(text) < 100:
            raise HTTPException(status_code=400, detail="文本太短，至少需要 100 个字符")

        logger.info(f"收到抽取请求，文本长度: {len(text)} 字符")
        result = _get_extraction().extract_and_import(text)

        if not result.get("success"):
            raise HTTPException(status_code=422, detail=result.get("error", "Extraction failed"))

        return JSONResponse(
            status_code=200,
            content={
                "code": 200,
                "message": f"抽取完成：{result['company']}，{result['entity_count']} 个实体",
                "data": result,
            },
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"文本抽取失败: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Extraction failed: {str(e)}")


# ============================================================================
# 文件上传抽取（⚠️ 消耗 LLM Token）
# ============================================================================

@router.post("/extract-file")
async def extract_from_file(file: UploadFile = File(...)):
    """
    上传文件并抽取实体导入知识图谱

    支持: .txt, .md
    ⚠️ 注意：此接口调用 LLM (XiaomiMimo)，会消耗 token。
    """
    # 校验文件类型
    if not file.filename:
        raise HTTPException(status_code=400, detail="No filename provided")

    ext = file.filename.rsplit(".", 1)[-1].lower() if "." in file.filename else ""
    if ext not in ("txt", "md"):
        raise HTTPException(status_code=400, detail=f"Unsupported file type: .{ext} (only .txt and .md)")

    try:
        content = await file.read()

        # 尝试解码
        try:
            text = content.decode("utf-8")
        except UnicodeDecodeError:
            text = content.decode("gbk", errors="ignore")

        if len(text) < 100:
            raise HTTPException(status_code=400, detail="文件内容太短，至少需要 100 个字符")

        logger.info(f"收到文件抽取请求: {file.filename}, 大小: {len(text)} 字符")

        result = _get_extraction().extract_and_import(text)

        if not result.get("success"):
            raise HTTPException(status_code=422, detail=result.get("error", "Extraction failed"))

        return JSONResponse(
            status_code=200,
            content={
                "code": 200,
                "message": f"抽取完成：{result['company']}，{result['entity_count']} 个实体",
                "data": {
                    **result,
                    "filename": file.filename,
                },
            },
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"文件抽取失败 ({file.filename}): {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Extraction failed: {str(e)}")


# ============================================================================
# 数据删除
# ============================================================================

@router.delete("/company/{name}")
async def delete_company_data(name: str):
    """
    删除指定公司的所有图谱数据（⚠️ 不可逆）

    删除前请确认公司名。
    """
    try:
        result = _get_neo4j().delete_company(name)

        if result.get("error"):
            raise HTTPException(status_code=500, detail=result["error"])

        logger.info(f"已删除公司图谱数据: {name}")
        return JSONResponse(
            status_code=200,
            content={
                "code": 200,
                "message": f"Company '{name}' deleted successfully",
                "data": result,
            },
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"删除公司失败 ({name}): {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="Failed to delete company data")
