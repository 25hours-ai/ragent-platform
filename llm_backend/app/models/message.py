from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Text, func, JSON
from sqlalchemy.orm import relationship
from app.core.database import Base

class Message(Base):
    __tablename__ = "messages"
    
    id = Column(Integer, primary_key=True, index=True)
    conversation_id = Column(Integer, ForeignKey("conversations.id", ondelete="CASCADE"))
    sender = Column(String(50), nullable=False)
    content = Column(Text, nullable=False)
    created_at = Column(DateTime, server_default=func.now())
    message_type = Column(String(20), default="text")
    ext_data = Column(JSON, nullable=True)  # v2.3: 存储 retrieved_docs 等额外元数据（不能叫metadata，SQLAlchemy保留字）
    
    # 关系
    conversation = relationship("Conversation", back_populates="messages") 