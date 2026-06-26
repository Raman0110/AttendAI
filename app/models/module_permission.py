from sqlalchemy import Column, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from app.core.audit_entity import AuditEntity


class ModulePermission(AuditEntity):
    __tablename__ = "module_permission"

    permission_id = Column(UUID(as_uuid=True), ForeignKey("permission.id"), nullable=False)
    module_id = Column(UUID(as_uuid=True), ForeignKey("module.id"), nullable=False)

    permission = relationship("Permission")
    module = relationship("Module")

    def __repr__(self):
        return f"<ModulePermission(permission_id={self.permission_id}, module_id={self.module_id})>"
