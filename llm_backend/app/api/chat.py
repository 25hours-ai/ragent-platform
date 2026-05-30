import os
from datetime import datetime
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from fastapi.responses import StreamingResponse

from app.core.logger import get_logger, log_structured
from app.core.sse import format_sse_error, format_sse_response
from app.schemas.chat import ChatMessage, RAGChatRequest, ReasonRequest
from app.services.conversation_service import ConversationService
from app.services.llm_factory import LLMFactory
from app.services.rag_chat_service import RAGChatService

logger = get_logger("api.chat")

router = APIRouter()
legacy_router = APIRouter()


async def _sse_from_chat_service(chat_service, **kwargs):
    try:
        async for chunk in chat_service.generate_stream(
            on_complete=ConversationService.save_message,
            **kwargs,
        ):
            yield chunk
    except Exception as stream_error:
        logger.error(f"Stream generation error: {stream_error}", exc_info=True)
        yield format_sse_error(str(stream_error))


@router.post("/chat")
async def chat_endpoint(request: ChatMessage):
    """GraphRAG 流式对话（SSE）。"""
    try:
        if not request.messages or not isinstance(request.messages, list):
            raise ValueError("messages 必须为非空列表")

        logger.info(
            f"Chat user={request.user_id} conversation={request.conversation_id}"
        )
        chat_service = LLMFactory.create_chat_service()

        return StreamingResponse(
            _sse_from_chat_service(
                chat_service,
                messages=request.messages,
                user_id=request.user_id,
                conversation_id=request.conversation_id,
            ),
            media_type="text/event-stream",
        )
    except ValueError as ve:
        raise HTTPException(status_code=400, detail=str(ve))
    except Exception as e:
        logger.error(f"Chat error: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="Internal server error occurred")


@router.post("/reason")
async def reason_endpoint(request: ReasonRequest):
    """推理模式流式接口。"""
    try:
        logger.info(f"Reasoning user={request.user_id}")
        reasoner = LLMFactory.create_reasoner_service()
        if reasoner is None:
            raise HTTPException(status_code=501, detail="推理服务尚未实现")

        log_structured(
            "reason_request",
            {
                "user_id": request.user_id,
                "message_count": len(request.messages),
                "last_message": request.messages[-1]["content"][:100] + "...",
            },
        )

        async def generate():
            try:
                async for chunk in reasoner.generate_stream(request.messages):
                    if isinstance(chunk, str) and chunk.startswith("data: "):
                        yield chunk
                    else:
                        yield format_sse_response(str(chunk))
            except Exception as e:
                yield format_sse_error(str(e))

        return StreamingResponse(generate(), media_type="text/event-stream")
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Reasoning error: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@legacy_router.post("/chat-rag")
async def rag_chat_endpoint(request: RAGChatRequest):
    """基于知识库的问答（兼容旧路径 /chat-rag）。"""
    try:
        logger.info(f"RAG chat user={request.user_id}")
        rag_chat_service = RAGChatService()

        async def save_callback(conversation_id, content, role):
            await ConversationService.save_message(conversation_id, content, role)

        return StreamingResponse(
            _sse_from_chat_service(
                rag_chat_service,
                messages=request.messages,
                user_id=request.user_id,
                conversation_id=request.index_id,
                on_complete=save_callback,
            ),
            media_type="text/event-stream",
        )
    except Exception as e:
        logger.error(f"RAG chat error: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/upload/image")
async def upload_image(
    image: UploadFile = File(...),
    user_id: int = Form(...),
    conversation_id: Optional[str] = Form(None),
):
    """上传聊天图片。"""
    try:
        image_dir = Path("uploads/images")
        if conversation_id:
            image_dir = image_dir / conversation_id
        image_dir.mkdir(parents=True, exist_ok=True)

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        original_name, ext = os.path.splitext(image.filename or "image")
        new_filename = f"{original_name}_{timestamp}{ext}"
        image_path = image_dir / new_filename

        content = await image.read()
        with open(image_path, "wb") as f:
            f.write(content)

        image_info = {
            "filename": new_filename,
            "original_name": image.filename,
            "size": len(content),
            "type": image.content_type,
            "path": str(image_path).replace("\\", "/"),
            "user_id": user_id,
            "conversation_id": conversation_id,
            "upload_time": timestamp,
        }
        logger.info(f"Image uploaded: {image_info}")
        return image_info
    except Exception as e:
        logger.error(f"Image upload failed: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))
