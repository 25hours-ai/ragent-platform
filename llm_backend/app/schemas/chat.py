from typing import Dict, List, Optional

from pydantic import BaseModel


class ChatMessage(BaseModel):
    messages: List[Dict[str, str]]
    user_id: int
    conversation_id: int


class ReasonRequest(BaseModel):
    messages: List[Dict[str, str]]
    user_id: int


class RAGChatRequest(BaseModel):
    messages: List[Dict[str, str]]
    index_id: str
    user_id: int


class CreateConversationRequest(BaseModel):
    user_id: int


class UpdateConversationNameRequest(BaseModel):
    name: str
    user_id: int
