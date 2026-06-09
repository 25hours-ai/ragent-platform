from sqlalchemy import Column, Integer, String, DateTime, Boolean, ForeignKey, func
from sqlalchemy.orm import relationship
from app.core.database import Base


class RefreshToken(Base):
    __tablename__ = "refresh_tokens"

    id = Column(Integer, primary_key=True, index=True)
    token_hash = Column(String(64), unique=True, nullable=False, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    expires_at = Column(DateTime, nullable=False)
    is_revoked = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime, server_default=func.now())
    revoked_at = Column(DateTime, nullable=True)
    device_info = Column(String(255), nullable=True)

    user = relationship("User", back_populates="refresh_tokens")

    def revoke(self):
        """撤销该 token"""
        self.is_revoked = True
        self.revoked_at = func.now()

    def is_valid(self) -> bool:
        """检查 token 是否有效"""
        from datetime import datetime
        return not self.is_revoked and self.expires_at > datetime.utcnow()