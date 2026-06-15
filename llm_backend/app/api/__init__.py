from fastapi import APIRouter

from .auth import router as auth_router
from .chat import legacy_router as chat_legacy_router
from .chat import router as chat_router
from .conversations import router as conversations_router
from .graph import router as graph_router
from .knowledge import router as knowledge_router
from .preview import router as preview_router
from .settings import router as settings_router

__all__ = ["api_router", "chat_legacy_router"]

api_router = APIRouter()

api_router.include_router(auth_router, tags=["authentication"])
api_router.include_router(chat_router, tags=["chat"])
api_router.include_router(
    conversations_router, prefix="/conversations", tags=["conversations"]
)
api_router.include_router(graph_router, prefix="/graph", tags=["Knowledge Graph"])
api_router.include_router(knowledge_router, prefix="/knowledge", tags=["Knowledge"])
# preview.py 已经定义了 prefix="/api/preview"，这里不需要再添加前缀
api_router.include_router(preview_router, tags=["Preview"])
api_router.include_router(settings_router, prefix="/settings", tags=["System Settings"])
