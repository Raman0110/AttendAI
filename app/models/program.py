from sqlalchemy import Column, String, Integer
from app.core.audit_entity import AuditEntity


class Program(AuditEntity):
    __tablename__ = "programs"

    name = Column(String(100), unique=True, nullable=False, index=True)
    code = Column(String(20), unique=True, nullable=False, index=True)
    description = Column(String(255), nullable=True)
    sort_order = Column(Integer, nullable=True)

    def __repr__(self):
        return f"<Program(name={self.name}, code={self.code})>"
