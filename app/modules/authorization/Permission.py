from sqlalchemy import Column, String, Integer
from app.core.audit_entity import AuditEntity


class Permission(AuditEntity):
    __tablename__ = "permission"
    __table_args__ = {"schema": "authorization"}

    name = Column(String(100), unique=True, nullable=False)
    alias = Column(String(100), nullable=True)
    description = Column(String(255), nullable=True)
    sort_order = Column(Integer, nullable=True)
