from sqlalchemy import Column, String, Integer, Index, text
from app.core.audit_entity import AuditEntity


class Permission(AuditEntity):
    __tablename__ = "permission"
    __table_args__ = (
        Index("uq_permission_name_active", "name", unique=True, postgresql_where=text("is_deleted = false")),
        {"schema": "authorization"},
    )

    name = Column(String(100), unique=False, nullable=False)
    alias = Column(String(100), nullable=True)
    description = Column(String(255), nullable=True)
    sort_order = Column(Integer, nullable=True)
