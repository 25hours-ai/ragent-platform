from fastapi import APIRouter, HTTPException

from app.core.logger import get_logger
from app.schemas.chat import CreateConversationRequest, UpdateConversationNameRequest
from app.services.conversation_service import ConversationService

logger = get_logger("api.conversations")

router = APIRouter()


@router.post("")
async def create_conversation(request: CreateConversationRequest):
    try:
        conversation_id = await ConversationService.create_conversation(request.user_id)
        return {"id": conversation_id, "conversation_id": conversation_id}
    except Exception as e:
        logger.error(f"Error creating conversation: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/user/{user_id}")
async def get_user_conversations(user_id: int):
    try:
        return await ConversationService.get_user_conversations(user_id)
    except Exception as e:
        logger.error(f"Error getting conversations: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{conversation_id}/messages")
async def get_conversation_messages(conversation_id: int, user_id: int):
    try:
        return await ConversationService.get_conversation_messages(
            conversation_id, user_id
        )
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        logger.error(f"Error getting messages: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/{conversation_id}")
async def delete_conversation(conversation_id: int, user_id: int):
    try:
        result = await ConversationService.delete_conversation(conversation_id, user_id)
        if result:
            return {"message": "会话已删除"}
        raise HTTPException(status_code=404, detail="会话未找到或无权限删除")
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"删除会话失败: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.put("/{conversation_id}/name")
async def update_conversation_name(
    conversation_id: int,
    request: UpdateConversationNameRequest,
):
    try:
        result = await ConversationService.update_conversation_title(
            conversation_id, request.user_id, request.name
        )
        if result:
            return {"message": "会话名称已更新"}
        raise HTTPException(status_code=404, detail="会话未找到或无权限修改")
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"更新会话名称失败: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/{conversation_id}/messages")
async def clear_conversation_messages(conversation_id: int, user_id: int):
    try:
        result = await ConversationService.clear_conversation_messages(
            conversation_id, user_id
        )
        if result:
            return {"message": "会话消息已清空"}
        raise HTTPException(status_code=404, detail="会话未找到")
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"清空会话消息失败: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))
