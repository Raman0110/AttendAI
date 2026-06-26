from sqlalchemy import Column, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from app.core.audit_entity import AuditEntity


class RoleModulePermission(AuditEntity):
    __tablename__ = "role_module_permission"

    role_id = Column(UUID(as_uuid=True), ForeignKey("roles.id"), nullable=False)
    module_permission_id = Column(UUID(as_uuid=True), ForeignKey("module_permission.id"), nullable=False)

    role = relationship("Role")
    module_permission = relationship("ModulePermission")

    def __repr__(self):
        return f"<RoleModulePermission(role_id={self.role_id}, module_permission_id={self.module_permission_id})>"
