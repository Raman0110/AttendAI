from datetime import date
from typing import List, Optional
from uuid import UUID

from sqlalchemy import or_
from sqlalchemy.orm import Session, joinedload

from app.core.base_repository import BaseRepository
from app.modules.holiday.Holiday import Holiday


class HolidayRepository(BaseRepository[Holiday]):

    def __init__(self):
        super().__init__(Holiday)

    def get_by_date_and_program(self, db: Session, holiday_date: date, program_id: Optional[UUID]) -> Optional[Holiday]:
        q = db.query(Holiday).filter(Holiday.date == holiday_date, Holiday.is_deleted == False)
        if program_id is None:
            q = q.filter(Holiday.program_id == None)
        else:
            q = q.filter(Holiday.program_id == program_id)
        return q.first()

    def exists_date(self, db: Session, holiday_date: date, program_id: Optional[UUID]) -> bool:
        return self.get_by_date_and_program(db, holiday_date, program_id) is not None

    def get_by_date_range(self, db: Session, start_date: date, end_date: date, program_id: Optional[UUID] = None) -> List[Holiday]:
        q = db.query(Holiday).options(joinedload(Holiday.program)).filter(
            Holiday.date >= start_date,
            Holiday.date <= end_date,
            Holiday.is_deleted == False,
            Holiday.is_active == True,
        )
        if program_id is not None:
            # institute-wide + specific program
            q = q.filter(or_(Holiday.program_id == None, Holiday.program_id == program_id))
        q = q.order_by(Holiday.date.asc())
        return q.all()

    def get_all_filtered(self, db: Session, program_id: Optional[UUID] = None, start_date: Optional[date] = None, end_date: Optional[date] = None, skip: int = 0, limit: int = 100) -> List[Holiday]:
        q = db.query(Holiday).options(joinedload(Holiday.program)).filter(Holiday.is_deleted == False)
        if program_id is not None:
            q = q.filter(or_(Holiday.program_id == None, Holiday.program_id == program_id))
        if start_date is not None:
            q = q.filter(Holiday.date >= start_date)
        if end_date is not None:
            q = q.filter(Holiday.date <= end_date)
        q = q.order_by(Holiday.date.desc()).offset(skip).limit(limit)
        return q.all()

    def count_in_range(self, db: Session, program_id: Optional[UUID], start_date: date, end_date: date) -> int:
        q = db.query(Holiday).filter(
            Holiday.date >= start_date,
            Holiday.date <= end_date,
            Holiday.is_deleted == False,
            Holiday.is_active == True,
        )
        if program_id is not None:
            # count institute-wide + program-specific, but avoid double count: just count distinct dates?
            # For program-specific total_days subtraction, we need count of distinct holiday dates that apply to this program
            q = q.filter(or_(Holiday.program_id == None, Holiday.program_id == program_id))
        # distinct dates only – if both institute-wide and program-specific same date, count once
        # Use distinct date
        rows = q.all()
        distinct = set(r.date for r in rows)
        return len(distinct)

    def get_distinct_dates_in_range(self, db: Session, program_id: Optional[UUID], start_date: date, end_date: date) -> set[date]:
        q = db.query(Holiday.date).filter(
            Holiday.date >= start_date,
            Holiday.date <= end_date,
            Holiday.is_deleted == False,
            Holiday.is_active == True,
        )
        if program_id is not None:
            q = q.filter(or_(Holiday.program_id == None, Holiday.program_id == program_id))
        rows = q.all()
        return set(r[0] for r in rows)
