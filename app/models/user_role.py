from sqlalchemy import Column, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from app.core.audit_entity import AuditEntity


class UserRole(AuditEntity):
    __tablename__ = "user_role"

    role_id = Column(UUID(as_uuid=True), ForeignKey("roles.id"), nullable=False)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)

    role = relationship("Role")
    user = relationship("User", foreign_keys=[user_id], viewonly=True)

    def __repr__(self):
        return f"<UserRole(role_id={self.role_id}, user_id={self.user_id})>"
