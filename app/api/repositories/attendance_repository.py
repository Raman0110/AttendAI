from typing import Optional, List
from uuid import UUID
from datetime import date
from sqlalchemy.orm import Session
from app.core.base_repository import BaseRepository
from app.models.attendance_record import AttendanceRecord

class AttendanceRepository(BaseRepository[AttendanceRecord]):
    def __init__(self):
        super().__init__(AttendanceRecord)

    def get_by_student(self, db: Session, student_id: UUID) -> List[AttendanceRecord]:
        return (
            db.query(AttendanceRecord)
            .filter(
                AttendanceRecord.student_id == student_id,
                AttendanceRecord.is_deleted == False
            )
            .order_by(AttendanceRecord.date.desc())
            .all()
        )

    def get_by_student_and_date(self, db: Session, student_id: UUID, date: date) -> Optional[AttendanceRecord]:
        return (
            db.query(AttendanceRecord)
            .filter(
                AttendanceRecord.student_id == student_id,
                AttendanceRecord.date == date,
                AttendanceRecord.is_deleted == False
            )
            .first()
        )

    def get_by_date(self, db: Session, date: date) -> List[AttendanceRecord]:
        return (
            db.query(AttendanceRecord)
            .filter(
                AttendanceRecord.date == date,
                AttendanceRecord.is_deleted == False
            )
            .all()
        )

    def get_by_date_range(self, db: Session, start_date: date, end_date: date) -> List[AttendanceRecord]:
        return (
            db.query(AttendanceRecord)
            .filter(
                AttendanceRecord.date >= start_date,
                AttendanceRecord.date <= end_date,
                AttendanceRecord.is_deleted == False
            )
            .order_by(AttendanceRecord.date.desc())
            .all()
        )

    def get_by_status(self, db: Session, status: str) -> List[AttendanceRecord]:
        return (
            db.query(AttendanceRecord)
            .filter(
                AttendanceRecord.status == status,
                AttendanceRecord.is_deleted == False
            )
            .all()
        )