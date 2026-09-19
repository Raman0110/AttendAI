from sqlalchemy import Column, String, Date, Time, Float, ForeignKey, Index, text, Boolean
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.core.database import Base
from app.core.base_entity import BaseEntity


class AttendanceRecord(BaseEntity):
    __tablename__ = "attendance_records"
    __table_args__ = (
        Index(
            "uq_attendance_user_date_subject_active",
            "user_id",
            "date",
            "subject_id",
            unique=True,
            postgresql_where=text("is_deleted = false"),
        ),
        {"schema": "attendance"},
    )

    user_id = Column(
        UUID(as_uuid=True),
        ForeignKey("auth.users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    subject_id = Column(
        UUID(as_uuid=True),
        ForeignKey("program.subjects.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    date = Column(Date, nullable=False)
    time = Column(Time, nullable=False)
    status = Column(String(20), nullable=False, default="present")
    confidence = Column(Float, nullable=True)
    is_excused = Column(Boolean, nullable=False, default=False, server_default="false")

    user = relationship("User")
    subject = relationship("Subject")
