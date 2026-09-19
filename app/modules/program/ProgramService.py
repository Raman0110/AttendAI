from typing import List
from uuid import UUID

from sqlalchemy.orm import Session

from app.core.exceptions import ConflictException, NotFoundException
from app.core.unit_of_work import UnitOfWork
from app.modules.program.Contracts.IProgramService import IProgramService
from app.modules.program.Contracts.IProgramRepository import IProgramRepository
from app.modules.program.Dtos.ProgramRequestDto import ProgramCreateRequestDto, ProgramUpdateRequestDto
from app.modules.program.Dtos.ProgramResponseDto import ProgramResponseDto
from app.modules.program.Mappers.ProgramMapper import ProgramMapper
from app.modules.program.ProgramRepository import ProgramRepository


class ProgramService(IProgramService):

    def __init__(self):
        self._repo: IProgramRepository = ProgramRepository()

    def get_all(self, db: Session, search: str | None = None, skip: int = 0, limit: int = 100) -> List[ProgramResponseDto]:
        programs = self._repo.get_all(db, skip=skip, limit=limit, search=search) if search else self._repo.get_all(db, skip=skip, limit=limit)
        return [ProgramMapper.to_response(p) for p in programs]

    def get_active(self, db: Session) -> List[ProgramResponseDto]:
        programs = self._repo.get_active(db)
        return [ProgramMapper.to_response(p) for p in programs]

    def get_by_id(self, db: Session, program_id: UUID) -> ProgramResponseDto:
        program = self._repo.get_by_id(db, program_id)
        if not program:
            raise NotFoundException(f"Program with id {program_id} not found")
        return ProgramMapper.to_response(program)

    def create(self, db: Session, payload: ProgramCreateRequestDto) -> ProgramResponseDto:
        # Deleted = gone: only active rows block. Partial index allows reuse via fresh INSERT.
        if self._repo.get_by_code(db, payload.code):
            raise ConflictException(f"Program with code '{payload.code}' already exists")

        program = ProgramMapper.to_entity(payload)
        with UnitOfWork(db) as uow:
            self._repo.add(db, program)
            uow.commit()
        return ProgramMapper.to_response(program)

    def update(self, db: Session, program_id: UUID, payload: ProgramUpdateRequestDto) -> ProgramResponseDto:
        program = self._repo.get_by_id(db, program_id)
        if not program:
            raise NotFoundException(f"Program with id {program_id} not found")

        if payload.code and payload.code != program.code:
            existing = self._repo.get_by_code(db, payload.code)
            if existing:
                raise ConflictException(f"Program with code '{payload.code}' already exists")

        program = ProgramMapper.to_updated_entity(program, payload)
        with UnitOfWork(db) as uow:
            self._repo.update(db, program)
            uow.commit()
        return ProgramMapper.to_response(program)

    def delete(self, db: Session, program_id: UUID) -> None:
        program = self._repo.get_by_id(db, program_id)
        if not program:
            raise NotFoundException(f"Program with id {program_id} not found")
        with UnitOfWork(db) as uow:
            self._repo.soft_delete(db, program)
            from app.core.cascade import cascade_on_program_delete
            cascade_on_program_delete(db, program_id)
            uow.commit()
