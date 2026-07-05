from typing import List
from uuid import UUID
from datetime import date

from sqlalchemy.orm import Session

from app.core.exceptions import NotFoundException, ConflictException
from app.core.unit_of_work import UnitOfWork
from app.modules.attendance.Contracts.IAttendanceService import IAttendanceService
from app.modules.attendance.Contracts.IAttendanceRepository import IAttendanceRepository
from app.modules.attendance.Dtos.AttendanceRequestDto import AttendanceCreateRequestDto, AttendanceUpdateRequestDto
from app.modules.attendance.Dtos.AttendanceResponseDto import AttendanceResponseDto
from app.modules.attendance.Mappers.AttendanceMapper import AttendanceMapper
from app.modules.attendance.AttendanceRepository import AttendanceRepository


class AttendanceService(IAttendanceService):

    def __init__(self):
        self._repo: IAttendanceRepository = AttendanceRepository()

    def get_by_user(self, db: Session, user_id: UUID) -> List[AttendanceResponseDto]:
        records = self._repo.get_by_user(db, user_id)
        return [AttendanceMapper.to_response(r) for r in records]

    def get_by_id(self, db: Session, record_id: UUID) -> AttendanceResponseDto:
        record = self._repo.get_by_id(db, record_id)
        if not record:
            raise NotFoundException(f"Attendance record with id {record_id} not found")
        return AttendanceMapper.to_response(record)

    def get_by_date(self, db: Session, date: date) -> List[AttendanceResponseDto]:
        records = self._repo.get_by_date(db, date)
        return [AttendanceMapper.to_response(r) for r in records]

    def get_by_date_range(self, db: Session, start_date: date, end_date: date) -> List[AttendanceResponseDto]:
        records = self._repo.get_by_date_range(db, start_date, end_date)
        return [AttendanceMapper.to_response(r) for r in records]

    def create(self, db: Session, payload: AttendanceCreateRequestDto) -> AttendanceResponseDto:
        existing = self._repo.get_by_user_and_date(db, payload.user_id, payload.date)
        if existing:
            raise ConflictException(
                f"Attendance already recorded for user {payload.user_id} on {payload.date}"
            )

        record = AttendanceMapper.to_entity(payload)
        with UnitOfWork(db) as uow:
            self._repo.add(db, record)
            uow.commit()
        return AttendanceMapper.to_response(record)

    def update(self, db: Session, record_id: UUID, payload: AttendanceUpdateRequestDto) -> AttendanceResponseDto:
        record = self._repo.get_by_id(db, record_id)
        if not record:
            raise NotFoundException(f"Attendance record with id {record_id} not found")

        record = AttendanceMapper.to_updated_entity(record, payload)
        with UnitOfWork(db) as uow:
            self._repo.update(db, record)
            uow.commit()
        return AttendanceMapper.to_response(record)

    def delete(self, db: Session, record_id: UUID) -> None:
        record = self._repo.get_by_id(db, record_id)
        if not record:
            raise NotFoundException(f"Attendance record with id {record_id} not found")
        with UnitOfWork(db) as uow:
            self._repo.soft_delete(db, record)
            uow.commit()
