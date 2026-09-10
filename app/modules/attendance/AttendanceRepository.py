from typing import Optional, List
from uuid import UUID
from datetime import date, datetime

from sqlalchemy.orm import Session, joinedload

from app.core.base_repository import BaseRepository
from app.modules.attendance.Contracts.IAttendanceRepository import IAttendanceRepository
from app.modules.attendance.AttendanceRecord import AttendanceRecord
from app.modules.auth.User import User


class AttendanceRepository(BaseRepository[AttendanceRecord], IAttendanceRepository):

    def __init__(self):
        super().__init__(AttendanceRecord)

    def get_by_user(self, db: Session, user_id: UUID) -> List[AttendanceRecord]:
        return (
            db.query(AttendanceRecord)
            .options(joinedload(AttendanceRecord.user), joinedload(AttendanceRecord.subject))
            .filter(AttendanceRecord.user_id == user_id, AttendanceRecord.is_deleted == False)
            .order_by(AttendanceRecord.date.desc())
            .all()
        )

    def get_by_user_with_filters(self, db: Session, user_id: UUID, start_date: Optional[date] = None, end_date: Optional[date] = None, subject_id: Optional[UUID] = None, status: Optional[str] = None, skip: int = 0, limit: int = 100) -> List[AttendanceRecord]:
        q = db.query(AttendanceRecord).options(joinedload(AttendanceRecord.user), joinedload(AttendanceRecord.subject)).filter(AttendanceRecord.user_id == user_id, AttendanceRecord.is_deleted == False)
        if start_date:
            q = q.filter(AttendanceRecord.date >= start_date)
        if end_date:
            q = q.filter(AttendanceRecord.date <= end_date)
        if subject_id:
            q = q.filter(AttendanceRecord.subject_id == subject_id)
        if status:
            q = q.filter(AttendanceRecord.status == status)
        return q.order_by(AttendanceRecord.date.desc(), AttendanceRecord.time.desc()).offset(skip).limit(limit).all()

    def get_by_user_and_date(self, db: Session, user_id: UUID, date: date) -> Optional[AttendanceRecord]:
        return (
            db.query(AttendanceRecord)
            .options(joinedload(AttendanceRecord.user), joinedload(AttendanceRecord.subject))
            .filter(
                AttendanceRecord.user_id == user_id,
                AttendanceRecord.date == date,
                AttendanceRecord.is_deleted == False,
            )
            .first()
        )

    def get_by_user_and_date_and_subject(self, db: Session, user_id: UUID, date: date, subject_id: UUID) -> Optional[AttendanceRecord]:
        return (
            db.query(AttendanceRecord)
            .options(joinedload(AttendanceRecord.user), joinedload(AttendanceRecord.subject))
            .filter(
                AttendanceRecord.user_id == user_id,
                AttendanceRecord.date == date,
                AttendanceRecord.subject_id == subject_id,
                AttendanceRecord.is_deleted == False,
            )
            .first()
        )

    def get_by_date(self, db: Session, date: date) -> List[AttendanceRecord]:
        return (
            db.query(AttendanceRecord)
            .options(joinedload(AttendanceRecord.user), joinedload(AttendanceRecord.subject))
            .filter(AttendanceRecord.date == date, AttendanceRecord.is_deleted == False)
            .all()
        )

    def get_by_date_range(self, db: Session, start_date: date, end_date: date) -> List[AttendanceRecord]:
        return (
            db.query(AttendanceRecord)
            .options(joinedload(AttendanceRecord.user), joinedload(AttendanceRecord.subject))
            .filter(
                AttendanceRecord.date >= start_date,
                AttendanceRecord.date <= end_date,
                AttendanceRecord.is_deleted == False,
            )
            .order_by(AttendanceRecord.date.desc())
            .all()
        )

    def get_by_date_with_filters(
        self, db: Session, date: date,
        program_id: Optional[UUID] = None,
        semester_id: Optional[UUID] = None,
        subject_id: Optional[UUID] = None,
    ) -> List[AttendanceRecord]:
        query = (
            db.query(AttendanceRecord)
            .options(joinedload(AttendanceRecord.user), joinedload(AttendanceRecord.subject))
            .filter(AttendanceRecord.date == date, AttendanceRecord.is_deleted == False)
        )
        if subject_id:
            query = query.filter(AttendanceRecord.subject_id == subject_id)
        if program_id or semester_id:
            query = query.join(User, AttendanceRecord.user_id == User.id)
        if program_id:
            query = query.filter(User.program_id == program_id)
        if semester_id:
            query = query.filter(User.semester_id == semester_id)
        return query.all()

    def get_recent(self, db: Session, limit: int = 10) -> List[AttendanceRecord]:
        return (
            db.query(AttendanceRecord)
            .options(joinedload(AttendanceRecord.user), joinedload(AttendanceRecord.subject))
            .filter(AttendanceRecord.is_deleted == False)
            .order_by(AttendanceRecord.created_at.desc())
            .limit(limit)
            .all()
        )

    def get_today(self, db: Session) -> List[AttendanceRecord]:
        today = date.today()
        return self.get_by_date(db, today)

    def get_by_date_range_with_filters(
        self, db: Session, start_date: date, end_date: date,
        program_id: Optional[UUID] = None,
        semester_id: Optional[UUID] = None,
        subject_id: Optional[UUID] = None,
    ) -> List[AttendanceRecord]:
        query = (
            db.query(AttendanceRecord)
            .options(joinedload(AttendanceRecord.user), joinedload(AttendanceRecord.subject))
            .filter(
                AttendanceRecord.date >= start_date,
                AttendanceRecord.date <= end_date,
                AttendanceRecord.is_deleted == False,
            )
        )
        if subject_id:
            query = query.filter(AttendanceRecord.subject_id == subject_id)
        if program_id or semester_id:
            query = query.join(User, AttendanceRecord.user_id == User.id)
        if program_id:
            query = query.filter(User.program_id == program_id)
        if semester_id:
            query = query.filter(User.semester_id == semester_id)
        return query.order_by(AttendanceRecord.date.asc()).all()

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
