from sqlalchemy import Column, String, Date, Time, Float, ForeignKey, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from app.core.database import Base
from app.core.base_entity import BaseEntity

class AttendanceRecord(BaseEntity):
    __tablename__ = "attendance_records"
    __table_args__ = (
        UniqueConstraint('student_id', 'date', name='uq_attendance_student_date'),
    )

    student_id = Column(
        UUID(as_uuid=True),
        ForeignKey("students.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    date = Column(Date, nullable=False)
    time = Column(Time, nullable=False)

    status = Column(String(20), nullable=False, default="present")

    confidence = Column(Float, nullable=True)

    student = relationship("Student", back_populates="attendance_records")

    def __repr__(self):
        return f"<AttendanceRecord(student_id={self.student_id}, date={self.date}, status={self.status})>"