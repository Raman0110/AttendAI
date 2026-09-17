from sqlalchemy import Column, String, Boolean, Text, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.core.audit_entity import AuditEntity


class Notification(AuditEntity):
    __tablename__ = "notifications"
    __table_args__ = {"schema": "attendance"}

    user_id = Column(UUID(as_uuid=True), ForeignKey("auth.users.id", ondelete="CASCADE"), nullable=False, index=True)
    title = Column(String(200), nullable=False)
    body = Column(Text, nullable=True)
    type = Column(String(30), nullable=False, index=True)  # absent/late/leave_request/leave_approved/leave_rejected/notice
    link = Column(String(300), nullable=True)
    is_read = Column(Boolean, nullable=False, default=False, server_default="false")

    user = relationship("User", foreign_keys=[user_id])
