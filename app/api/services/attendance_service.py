from uuid import UUID
from typing import List, Optional
from datetime import date
from sqlalchemy.orm import Session
from app.api.repositories.attendance_repository import AttendanceRepository
from app.core.exceptions import NotFoundException, ConflictException
from app.core.unit_of_work import UnitOfWork
from app.models.attendance_record import AttendanceRecord
from app.shared.schemas.attendance_schema import AttendanceCreate, AttendanceUpdate

class AttendanceService:
    def __init__(self):
        self._repo = AttendanceRepository()

    def get_by_student(self, db: Session, student_id: UUID) -> List[AttendanceRecord]:
        return self._repo.get_by_student(db, student_id)

    def get_by_id(self, db: Session, record_id: UUID) -> AttendanceRecord:
        record = self._repo.get_by_id(db, record_id)
        if not record:
            raise NotFoundException(f"Attendance record with id {record_id} not found")
        return record

    def get_by_date(self, db: Session, date: date) -> List[AttendanceRecord]:
        return self._repo.get_by_date(db, date)

    def get_by_date_range(self, db: Session, start_date: date, end_date: date) -> List[AttendanceRecord]:
        return self._repo.get_by_date_range(db, start_date, end_date)

    def create(self, db: Session, payload: AttendanceCreate) -> AttendanceRecord:
        # Check if attendance already exists for this student on this date
        existing = self._repo.get_by_student_and_date(db, payload.student_id, payload.date)
        if existing:
            raise ConflictException(
                f"Attendance already recorded for student {payload.student_id} on {payload.date}"
            )

        record = AttendanceRecord(
            student_id=payload.student_id,
            date=payload.date,
            time=payload.time,
            status=payload.status,
            confidence=payload.confidence
        )

        with UnitOfWork(db) as uow:
            self._repo.add(db, record)
            uow.commit()

        return record

    def update(self, db: Session, record_id: UUID, payload: AttendanceUpdate) -> AttendanceRecord:
        record = self.get_by_id(db, record_id)

        if payload.time is not None:
            record.time = payload.time
        if payload.status is not None:
            record.status = payload.status
        if payload.confidence is not None:
            record.confidence = payload.confidence

        with UnitOfWork(db) as uow:
            self._repo.update(db, record)
            uow.commit()

        return record

    def delete(self, db: Session, record_id: UUID) -> None:
        record = self.get_by_id(db, record_id)
        with UnitOfWork(db) as uow:
            self._repo.soft_delete(db, record)
            uow.commit()