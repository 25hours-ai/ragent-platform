"""
系统设置 API
"""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional
from app.core.config import settings
from app.core.logger import get_logger

logger = get_logger(service="settings")

router = APIRouter()


class SystemSettings(BaseModel):
    """系统设置模型"""
    kg_enabled: bool = False


class SettingsResponse(BaseModel):
    """设置响应模型"""
    success: bool
    data: Optional[SystemSettings] = None
    message: str = ""


@router.get("/settings", response_model=SettingsResponse)
async def get_settings():
    """获取系统设置"""
    try:
        return SettingsResponse(
            success=True,
            data=SystemSettings(kg_enabled=settings.KG_ENABLED),
            message="获取设置成功"
        )
    except Exception as e:
        logger.error(f"获取系统设置失败: {e}")
        raise HTTPException(status_code=500, detail="获取系统设置失败")


@router.put("/settings", response_model=SettingsResponse)
async def update_settings(new_settings: SystemSettings):
    """更新系统设置"""
    try:
        # 更新内存中的配置
        settings.KG_ENABLED = new_settings.kg_enabled

        logger.info(f"系统设置已更新: KG_ENABLED={settings.KG_ENABLED}")

        return SettingsResponse(
            success=True,
            data=new_settings,
            message="设置更新成功"
        )
    except Exception as e:
        logger.error(f"更新系统设置失败: {e}")
        raise HTTPException(status_code=500, detail="更新系统设置失败")
