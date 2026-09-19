from sqlalchemy import Column, ForeignKey, Index, text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from app.core.audit_entity import AuditEntity


class ProgramSemester(AuditEntity):
    __tablename__ = "program_semesters"
    __table_args__ = (
        Index(
            "uq_program_semester_active",
            "program_id",
            "semester_id",
            unique=True,
            postgresql_where=text("is_deleted = false"),
        ),
        {"schema": "program"},
    )

    program_id = Column(UUID(as_uuid=True), ForeignKey("program.programs.id"), nullable=False, index=True)
    semester_id = Column(UUID(as_uuid=True), ForeignKey("semester.semesters.id"), nullable=False, index=True)

    program = relationship("Program", foreign_keys=[program_id])
    semester = relationship("Semester", foreign_keys=[semester_id])