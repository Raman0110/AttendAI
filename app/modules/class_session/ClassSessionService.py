import logging
from typing import List
from uuid import UUID
from datetime import date

from sqlalchemy.orm import Session

from app.core.exceptions import NotFoundException, ConflictException
from app.core.unit_of_work import UnitOfWork
from app.modules.class_session.Contracts.IClassSessionService import IClassSessionService
from app.modules.class_session.Contracts.IClassSessionRepository import IClassSessionRepository
from app.modules.class_session.Dtos.ClassSessionRequestDto import ClassSessionCreateRequestDto
from app.modules.class_session.Dtos.ClassSessionResponseDto import ClassSessionResponseDto
from app.modules.class_session.Mappers.ClassSessionMapper import ClassSessionMapper
from app.modules.class_session.ClassSessionRepository import ClassSessionRepository

logger = logging.getLogger(__name__)


class ClassSessionService(IClassSessionService):

    def __init__(self):
        self._repo: IClassSessionRepository = ClassSessionRepository()

    def create(self, db: Session, payload: ClassSessionCreateRequestDto) -> ClassSessionResponseDto:
        existing = self._repo.get_by_program_semester_date_range(
            db, payload.program_id, payload.semester_id, payload.date, payload.date,
        )
        if existing:
            raise ConflictException(f"Session already exists for this program/semester on {payload.date}")

        entity = ClassSessionMapper.to_entity(payload)
        with UnitOfWork(db) as uow:
            self._repo.add(db, entity)
            uow.commit()
        return ClassSessionMapper.to_response(entity)

    def get_by_range(
        self, db: Session, program_id: UUID, semester_id: UUID,
        start_date: date, end_date: date,
    ) -> List[ClassSessionResponseDto]:
        sessions = self._repo.get_by_program_semester_date_range(db, program_id, semester_id, start_date, end_date)
        return [ClassSessionMapper.to_response(s) for s in sessions]

    def delete(self, db: Session, session_id: UUID) -> None:
        session = self._repo.get_by_id(db, session_id)
        if not session:
            raise NotFoundException(f"Class session with id {session_id} not found")
        with UnitOfWork(db) as uow:
            self._repo.soft_delete(db, session)
            uow.commit()

    def count_sessions(
        self, db: Session, program_id: UUID, semester_id: UUID,
        start_date: date, end_date: date,
    ) -> int:
        return self._repo.count_by_program_semester_date_range(db, program_id, semester_id, start_date, end_date)