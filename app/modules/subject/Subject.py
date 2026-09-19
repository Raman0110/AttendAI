from sqlalchemy import Column, String, Integer, Index, text
from app.core.base_entity import BaseEntity


class Subject(BaseEntity):
    __tablename__ = "subjects"
    __table_args__ = (
        Index("uq_subjects_name_active", "name", unique=True, postgresql_where=text("is_deleted = false")),
        Index("uq_subjects_code_active", "code", unique=True, postgresql_where=text("is_deleted = false")),
        {"schema": "program"},
    )

    name = Column(String(100), unique=False, nullable=False, index=True)
    code = Column(String(20), unique=False, nullable=False, index=True)
    description = Column(String(255), nullable=True)
    duration = Column(Integer, nullable=False, default=0)
