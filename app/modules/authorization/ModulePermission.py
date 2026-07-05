from sqlalchemy import Column, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from app.core.audit_entity import AuditEntity


class ModulePermission(AuditEntity):
    __tablename__ = "module_permission"
    __table_args__ = {"schema": "authorization"}

    permission_id = Column(UUID(as_uuid=True), ForeignKey("authorization.permission.id"), nullable=False)
    module_id = Column(UUID(as_uuid=True), ForeignKey("authorization.module.id"), nullable=False)

    permission = relationship("Permission")
    module = relationship("Module")
