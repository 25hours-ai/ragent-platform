from app.core.config import settings
from app.core.logger import get_logger

logger = get_logger(__name__)


def get_langfuse():
    """获取 Langfuse 客户端"""
    if not settings.LANGFUSE_ENABLED:
        return None
    
    try:
        from langfuse import Langfuse
        langfuse = Langfuse(
            secret_key=settings.LANGFUSE_SECRET_KEY,
            public_key=settings.LANGFUSE_PUBLIC_KEY,
            host=settings.LANGFUSE_HOST
        )
        logger.info("Langfuse 客户端初始化成功")
        return langfuse
    except Exception as e:
        logger.error(f"Failed to initialize Langfuse: {e}")
        return None


def get_langchain_callback(session_id: str = "ragent-platform", user_id: str = None):
    """获取 Langchain Callback Handler
    
    Args:
        session_id: 会话 ID
        user_id: 用户 ID
    """
    if not settings.LANGFUSE_ENABLED:
        return []
    
    try:
        # 在 langfuse 4.x 中，CallbackHandler 在 langfuse.langchain 下
        from langfuse.langchain import LangfuseCallbackHandler
        callback = LangfuseCallbackHandler(
            secret_key=settings.LANGFUSE_SECRET_KEY,
            public_key=settings.LANGFUSE_PUBLIC_KEY,
            host=settings.LANGFUSE_HOST,
            session_id=session_id,
            user_id=user_id
        )
        logger.info(f"Langfuse Langchain callback initialized (session: {session_id})")
        return [callback]
    except Exception as e:
        logger.error(f"Failed to initialize Langfuse callback: {e}")
        return []
