from sqlalchemy import Column, ForeignKey, Index, text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from app.core.audit_entity import AuditEntity


class ProgramSemesterSubject(AuditEntity):
    """Curriculum mapping: which subjects belong to a program's semester.

    Same subject reusable across programs/semesters (many-to-many).
    Teacher assignments and class sessions are validated against this.
    """

    __tablename__ = "program_semester_subjects"
    __table_args__ = (
        Index(
            "uq_pss_triple_active",
            "program_id",
            "semester_id",
            "subject_id",
            unique=True,
            postgresql_where=text("is_deleted = false"),
        ),
        {"schema": "program"},
    )

    program_id = Column(UUID(as_uuid=True), ForeignKey("program.programs.id", ondelete="CASCADE"), nullable=False, index=True)
    semester_id = Column(UUID(as_uuid=True), ForeignKey("semester.semesters.id", ondelete="CASCADE"), nullable=False, index=True)
    subject_id = Column(UUID(as_uuid=True), ForeignKey("program.subjects.id", ondelete="CASCADE"), nullable=False, index=True)

    program = relationship("Program", foreign_keys=[program_id])
    semester = relationship("Semester", foreign_keys=[semester_id])
    subject = relationship("Subject", foreign_keys=[subject_id])
