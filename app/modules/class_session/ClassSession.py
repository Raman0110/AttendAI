from sqlalchemy import Column, String, Date, ForeignKey, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.core.base_entity import BaseEntity


class ClassSession(BaseEntity):
    __tablename__ = "class_sessions"
    __table_args__ = (
        UniqueConstraint("program_id", "semester_id", "date", name="uq_class_session_date"),
        {"schema": "attendance"},
    )

    program_id = Column(UUID(as_uuid=True), ForeignKey("program.programs.id", ondelete="CASCADE"), nullable=False, index=True)
    semester_id = Column(UUID(as_uuid=True), ForeignKey("semester.semesters.id", ondelete="CASCADE"), nullable=False, index=True)
    date = Column(Date, nullable=False)
    topic = Column(String(200), nullable=True)

    program = relationship("Program", foreign_keys=[program_id])
    semester = relationship("Semester", foreign_keys=[semester_id])