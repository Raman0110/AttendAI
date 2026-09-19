from sqlalchemy import Column, String, Date, ForeignKey, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from app.core.base_entity import BaseEntity

class LeaveRequest(BaseEntity):
    __tablename__ = "leave_requests"
    __table_args__ = {"schema": "attendance"}

    student_id = Column(UUID(as_uuid=True), ForeignKey("auth.users.id", ondelete="CASCADE"), nullable=False, index=True)
    program_id = Column(UUID(as_uuid=True), ForeignKey("program.programs.id", ondelete="CASCADE"), nullable=False)
    semester_id = Column(UUID(as_uuid=True), ForeignKey("semester.semesters.id", ondelete="CASCADE"), nullable=False)
    # Nullable: day-based leave (whole day) stores NULL; old per-subject rows keep values.
    subject_id = Column(UUID(as_uuid=True), ForeignKey("program.subjects.id", ondelete="CASCADE"), nullable=True)
    start_date = Column(Date, nullable=False)
    end_date = Column(Date, nullable=False)
    leave_type = Column(String(20), nullable=False)  # sick/casual
    reason = Column(Text, nullable=True)
    status = Column(String(20), nullable=False, default="pending")  # pending/approved/rejected
    reviewed_by = Column(UUID(as_uuid=True), ForeignKey("auth.users.id", ondelete="SET NULL"), nullable=True)
    reviewed_at = Column(Date, nullable=True)
    review_remarks = Column(Text, nullable=True)  # required when rejected

    student = relationship("User", foreign_keys=[student_id])
    subject = relationship("Subject", foreign_keys=[subject_id])
    reviewer = relationship("User", foreign_keys=[reviewed_by])
