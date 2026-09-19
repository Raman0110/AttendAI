from typing import List
from uuid import UUID

from sqlalchemy.orm import Session

from app.core.exceptions import ConflictException, NotFoundException
from app.core.unit_of_work import UnitOfWork
from app.modules.semester.Contracts.ISemesterService import ISemesterService
from app.modules.semester.Contracts.ISemesterRepository import ISemesterRepository
from app.modules.semester.Dtos.SemesterRequestDto import SemesterCreateRequestDto, SemesterUpdateRequestDto
from app.modules.semester.Dtos.SemesterResponseDto import SemesterResponseDto
from app.modules.semester.Mappers.SemesterMapper import SemesterMapper
from app.modules.semester.SemesterRepository import SemesterRepository


class SemesterService(ISemesterService):

    def __init__(self):
        self._repo: ISemesterRepository = SemesterRepository()

    def get_all(self, db: Session) -> List[SemesterResponseDto]:
        semesters = self._repo.get_all(db)
        return [SemesterMapper.to_response(s) for s in semesters]

    def get_active(self, db: Session) -> List[SemesterResponseDto]:
        semesters = self._repo.get_active(db)
        return [SemesterMapper.to_response(s) for s in semesters]

    def get_by_id(self, db: Session, semester_id: UUID) -> SemesterResponseDto:
        semester = self._repo.get_by_id(db, semester_id)
        if not semester:
            raise NotFoundException(f"Semester with id {semester_id} not found")
        return SemesterMapper.to_response(semester)

    def create(self, db: Session, payload: SemesterCreateRequestDto) -> SemesterResponseDto:
        # Deleted = gone: only active rows block. Partial index allows reuse via fresh INSERT.
        if self._repo.get_by_code(db, payload.code):
            raise ConflictException(f"Semester with code '{payload.code}' already exists")

        semester = SemesterMapper.to_entity(payload)
        with UnitOfWork(db) as uow:
            self._repo.add(db, semester)
            uow.commit()
        return SemesterMapper.to_response(semester)

    def update(self, db: Session, semester_id: UUID, payload: SemesterUpdateRequestDto) -> SemesterResponseDto:
        semester = self._repo.get_by_id(db, semester_id)
        if not semester:
            raise NotFoundException(f"Semester with id {semester_id} not found")

        if payload.code and payload.code != semester.code:
            existing = self._repo.get_by_code(db, payload.code)
            if existing:
                raise ConflictException(f"Semester with code '{payload.code}' already exists")

        semester = SemesterMapper.to_updated_entity(semester, payload)
        with UnitOfWork(db) as uow:
            self._repo.update(db, semester)
            uow.commit()
        return SemesterMapper.to_response(semester)

    def delete(self, db: Session, semester_id: UUID) -> None:
        semester = self._repo.get_by_id(db, semester_id)
        if not semester:
            raise NotFoundException(f"Semester with id {semester_id} not found")
        with UnitOfWork(db) as uow:
            self._repo.soft_delete(db, semester)
            from app.core.cascade import cascade_on_semester_delete
            cascade_on_semester_delete(db, semester_id)
            uow.commit()
