from sqlalchemy import Column, String, Integer, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from app.core.audit_entity import AuditEntity


class Semester(AuditEntity):
    __tablename__ = "semesters"
    __table_args__ = {"schema": "semester"}

    name = Column(String(100), unique=True, nullable=False, index=True)
    code = Column(String(20), unique=True, nullable=False, index=True)
    description = Column(String(255), nullable=True)
    sort_order = Column(Integer, nullable=True)
    program_id = Column(UUID(as_uuid=True), ForeignKey("program.programs.id"), nullable=True, index=True)

    program = relationship("Program", foreign_keys=[program_id])
