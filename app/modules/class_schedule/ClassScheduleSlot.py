from sqlalchemy import Column, ForeignKey, Integer, Time, Index, text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from app.core.audit_entity import AuditEntity


class ClassScheduleSlot(AuditEntity):
    """Recurring weekly timetable slot (admin-managed).

    day_of_week: 0=Monday ... 6=Sunday. Adjacent slots allowed;
    overlapping times for the same program+semester+day are rejected.
    """

    __tablename__ = "class_schedule_slots"
    __table_args__ = (
        Index(
            "uq_slot_start_active",
            "program_id",
            "semester_id",
            "day_of_week",
            "start_time",
            unique=True,
            postgresql_where=text("is_deleted = false"),
        ),
        {"schema": "attendance"},
    )

    program_id = Column(UUID(as_uuid=True), ForeignKey("program.programs.id", ondelete="CASCADE"), nullable=False, index=True)
    semester_id = Column(UUID(as_uuid=True), ForeignKey("semester.semesters.id", ondelete="CASCADE"), nullable=False, index=True)
    subject_id = Column(UUID(as_uuid=True), ForeignKey("program.subjects.id", ondelete="CASCADE"), nullable=False, index=True)
    teacher_id = Column(UUID(as_uuid=True), ForeignKey("auth.users.id", ondelete="CASCADE"), nullable=False, index=True)
    day_of_week = Column(Integer, nullable=False)
    start_time = Column(Time, nullable=False)
    end_time = Column(Time, nullable=False)

    program = relationship("Program", foreign_keys=[program_id])
    semester = relationship("Semester", foreign_keys=[semester_id])
    subject = relationship("Subject", foreign_keys=[subject_id])
    teacher = relationship("User", foreign_keys=[teacher_id])
