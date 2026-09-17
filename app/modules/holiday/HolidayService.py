from datetime import date
from typing import List, Optional
from uuid import UUID

from sqlalchemy.orm import Session

from app.core.exceptions import ConflictException, NotFoundException
from app.core.unit_of_work import UnitOfWork
from app.modules.holiday.Dtos.HolidayRequestDto import HolidayCreateRequestDto, HolidayUpdateRequestDto
from app.modules.holiday.Dtos.HolidayResponseDto import HolidayResponseDto
from app.modules.holiday.Mappers.HolidayMapper import HolidayMapper
from app.modules.holiday.HolidayRepository import HolidayRepository


class HolidayService:

    def __init__(self):
        self._repo = HolidayRepository()

    def get_all(self, db: Session, program_id: Optional[UUID] = None, start_date: Optional[date] = None, end_date: Optional[date] = None, skip: int = 0, limit: int = 100) -> List[HolidayResponseDto]:
        holidays = self._repo.get_all_filtered(db, program_id, start_date, end_date, skip, limit)
        return [HolidayMapper.to_response(h) for h in holidays]

    def get_by_id(self, db: Session, holiday_id: UUID) -> HolidayResponseDto:
        h = self._repo.get_by_id(db, holiday_id)
        if not h:
            raise NotFoundException(f"Holiday with id {holiday_id} not found")
        return HolidayMapper.to_response(h)

    def get_calendar(self, db: Session, year: int, program_id: Optional[UUID] = None):
        start = date(year, 1, 1)
        end = date(year, 12, 31)
        holidays = self._repo.get_by_date_range(db, start, end, program_id)
        # group by date iso
        grouped: dict[str, list] = {}
        for h in holidays:
            key = h.date.isoformat()
            dto = HolidayMapper.to_response(h)
            grouped.setdefault(key, []).append(dto.model_dump(mode="json"))
        return grouped

    def create(self, db: Session, payload: HolidayCreateRequestDto) -> HolidayResponseDto:
        # Duplicate check: same date + same program scope
        existing = self._repo.get_by_date_and_program(db, payload.date, payload.program_id)
        if existing:
            scope = "institute-wide" if payload.program_id is None else str(payload.program_id)
            raise ConflictException(f"Holiday already exists for {payload.date} ({scope})")
        entity = HolidayMapper.to_entity(payload)
        with UnitOfWork(db) as uow:
            self._repo.add(db, entity)
            uow.commit()
        # reload with program join
        db.refresh(entity)
        return HolidayMapper.to_response(entity)

    def update(self, db: Session, holiday_id: UUID, payload: HolidayUpdateRequestDto) -> HolidayResponseDto:
        entity = self._repo.get_by_id(db, holiday_id)
        if not entity:
            raise NotFoundException(f"Holiday with id {holiday_id} not found")
        # if date/program changing, check duplicate
        new_date = payload.date if payload.date is not None else entity.date
        # handle program_id clearing
        if "program_id" in payload.model_fields_set:
            new_program = payload.program_id
        else:
            new_program = entity.program_id
        if new_date != entity.date or new_program != entity.program_id:
            dup = self._repo.get_by_date_and_program(db, new_date, new_program)
            if dup and dup.id != entity.id:
                raise ConflictException(f"Holiday already exists for {new_date}")
        entity = HolidayMapper.to_updated_entity(entity, payload)
        with UnitOfWork(db) as uow:
            self._repo.update(db, entity)
            uow.commit()
        db.refresh(entity)
        return HolidayMapper.to_response(entity)

    def delete(self, db: Session, holiday_id: UUID) -> None:
        entity = self._repo.get_by_id(db, holiday_id)
        if not entity:
            raise NotFoundException(f"Holiday with id {holiday_id} not found")
        with UnitOfWork(db) as uow:
            self._repo.soft_delete(db, entity)
            uow.commit()
