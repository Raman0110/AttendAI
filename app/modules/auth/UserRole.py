from sqlalchemy import Column, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from app.core.audit_entity import AuditEntity


class UserRole(AuditEntity):
    __tablename__ = "user_role"
    __table_args__ = {"schema": "auth"}

    role_id = Column(UUID(as_uuid=True), ForeignKey("auth.roles.id"), nullable=False)
    user_id = Column(UUID(as_uuid=True), ForeignKey("auth.users.id"), nullable=False)

    role = relationship("Role")
    user = relationship("User", foreign_keys=[user_id], viewonly=True)
