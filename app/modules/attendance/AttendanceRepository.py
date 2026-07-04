from typing import Optional, List
from uuid import UUID
from datetime import date, datetime

from sqlalchemy.orm import Session

from app.core.base_repository import BaseRepository
from app.modules.attendance.Contracts.IAttendanceRepository import IAttendanceRepository
from app.modules.attendance.AttendanceRecord import AttendanceRecord


class AttendanceRepository(BaseRepository[AttendanceRecord], IAttendanceRepository):

    def __init__(self):
        super().__init__(AttendanceRecord)

    def get_by_user(self, db: Session, user_id: UUID) -> List[AttendanceRecord]:
        return (
            db.query(AttendanceRecord)
            .filter(AttendanceRecord.user_id == user_id, AttendanceRecord.is_deleted == False)
            .order_by(AttendanceRecord.date.desc())
            .all()
        )

    def get_by_user_and_date(self, db: Session, user_id: UUID, date: date) -> Optional[AttendanceRecord]:
        return (
            db.query(AttendanceRecord)
            .filter(
                AttendanceRecord.user_id == user_id,
                AttendanceRecord.date == date,
                AttendanceRecord.is_deleted == False,
            )
            .first()
        )

    def get_by_date(self, db: Session, date: date) -> List[AttendanceRecord]:
        return (
            db.query(AttendanceRecord)
            .filter(AttendanceRecord.date == date, AttendanceRecord.is_deleted == False)
            .all()
        )

    def get_by_date_range(self, db: Session, start_date: date, end_date: date) -> List[AttendanceRecord]:
        return (
            db.query(AttendanceRecord)
            .filter(
                AttendanceRecord.date >= start_date,
                AttendanceRecord.date <= end_date,
                AttendanceRecord.is_deleted == False,
            )
            .order_by(AttendanceRecord.date.desc())
            .all()
        )

    def get_today(self, db: Session) -> List[AttendanceRecord]:
        today = date.today()
        return self.get_by_date(db, today)

    def get_by_id(self, db: Session, id: UUID) -> Optional[AttendanceRecord]:
        return super().get_by_id(db, id)

    def get_all(self, db: Session, skip: int = 0, limit: int = 100) -> List[AttendanceRecord]:
        return super().get_all(db, skip=skip, limit=limit)

    def add(self, db: Session, entity: AttendanceRecord) -> AttendanceRecord:
        return super().add(db, entity)

    def update(self, db: Session, entity: AttendanceRecord) -> AttendanceRecord:
        return super().update(db, entity)

    def soft_delete(self, db: Session, entity: AttendanceRecord) -> AttendanceRecord:
        return super().soft_delete(db, entity)
