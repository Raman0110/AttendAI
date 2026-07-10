from sqlalchemy import Column, ForeignKey, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from app.core.audit_entity import AuditEntity


class TeacherAssignment(AuditEntity):
    __tablename__ = "teacher_assignments"
    __table_args__ = (
        UniqueConstraint("teacher_id", "program_id", "semester_id", "subject_id", name="uq_teacher_program_semester_subject"),
        {"schema": "auth"},
    )

    teacher_id = Column(UUID(as_uuid=True), ForeignKey("auth.users.id"), nullable=False, index=True)
    program_id = Column(UUID(as_uuid=True), ForeignKey("program.programs.id"), nullable=False, index=True)
    semester_id = Column(UUID(as_uuid=True), ForeignKey("semester.semesters.id"), nullable=False, index=True)
    subject_id = Column(UUID(as_uuid=True), ForeignKey("program.subjects.id"), nullable=False, index=True)

    teacher = relationship("User", foreign_keys=[teacher_id])
    program = relationship("Program", foreign_keys=[program_id])
    semester = relationship("Semester", foreign_keys=[semester_id])
    subject = relationship("Subject", foreign_keys=[subject_id])
