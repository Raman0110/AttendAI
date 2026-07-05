from sqlalchemy import Column, String, Integer
from app.core.audit_entity import AuditEntity


class Program(AuditEntity):
    __tablename__ = "programs"
    __table_args__ = {"schema": "program"}

    name = Column(String(100), unique=True, nullable=False, index=True)
    code = Column(String(20), unique=True, nullable=False, index=True)
    description = Column(String(255), nullable=True)
    sort_order = Column(Integer, nullable=True)
