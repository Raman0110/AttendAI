from sqlalchemy import Column, String, Integer, Index, text
from app.core.audit_entity import AuditEntity


class Semester(AuditEntity):
    __tablename__ = "semesters"
    __table_args__ = (
        Index("uq_semesters_name_active", "name", unique=True, postgresql_where=text("is_deleted = false")),
        Index("uq_semesters_code_active", "code", unique=True, postgresql_where=text("is_deleted = false")),
        {"schema": "semester"},
    )

    name = Column(String(100), unique=False, nullable=False, index=True)
    code = Column(String(20), unique=False, nullable=False, index=True)
    description = Column(String(255), nullable=True)
    sort_order = Column(Integer, nullable=True)