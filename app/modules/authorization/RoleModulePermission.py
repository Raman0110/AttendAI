from sqlalchemy import Column, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from app.core.audit_entity import AuditEntity


class RoleModulePermission(AuditEntity):
    __tablename__ = "role_module_permission"
    __table_args__ = {"schema": "authorization"}

    role_id = Column(UUID(as_uuid=True), ForeignKey("auth.roles.id"), nullable=False)
    module_permission_id = Column(UUID(as_uuid=True), ForeignKey("authorization.module_permission.id"), nullable=False)

    role = relationship("Role")
    module_permission = relationship("ModulePermission")
