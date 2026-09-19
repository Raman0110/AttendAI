from datetime import datetime
from sqlalchemy import Column, String, Date, DateTime, ForeignKey, Index, text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.core.base_entity import BaseEntity


class ClassSession(BaseEntity):
    __tablename__ = "class_sessions"
    __table_args__ = (
        Index(
            "uq_class_session_date_active",
            "program_id",
            "semester_id",
            "subject_id",
            "date",
            unique=True,
            postgresql_where=text("is_deleted = false"),
        ),
        {"schema": "attendance"},
    )

    program_id = Column(UUID(as_uuid=True), ForeignKey("program.programs.id", ondelete="CASCADE"), nullable=False, index=True)
    semester_id = Column(UUID(as_uuid=True), ForeignKey("semester.semesters.id", ondelete="CASCADE"), nullable=False, index=True)
    subject_id = Column(UUID(as_uuid=True), ForeignKey("program.subjects.id", ondelete="CASCADE"), nullable=False, index=True)
    teacher_id = Column(UUID(as_uuid=True), ForeignKey("auth.users.id", ondelete="CASCADE"), nullable=False, index=True)
    date = Column(Date, nullable=False)
    topic = Column(String(200), nullable=True)
    started_at = Column(DateTime, nullable=False)
    ended_at = Column(DateTime, nullable=True)

    program = relationship("Program", foreign_keys=[program_id])
    semester = relationship("Semester", foreign_keys=[semester_id])
    subject = relationship("Subject", foreign_keys=[subject_id])
    teacher = relationship("User", foreign_keys=[teacher_id])
