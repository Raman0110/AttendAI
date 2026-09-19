from typing import List
from uuid import UUID

from sqlalchemy.orm import Session

from app.core.exceptions import ConflictException, NotFoundException
from app.core.unit_of_work import UnitOfWork
from app.modules.subject.Contracts.ISubjectService import ISubjectService
from app.modules.subject.Contracts.ISubjectRepository import ISubjectRepository
from app.modules.subject.Dtos.SubjectRequestDto import SubjectCreateRequestDto, SubjectUpdateRequestDto
from app.modules.subject.Dtos.SubjectResponseDto import SubjectResponseDto
from app.modules.subject.Mappers.SubjectMapper import SubjectMapper
from app.modules.subject.SubjectRepository import SubjectRepository


class SubjectService(ISubjectService):

    def __init__(self):
        self._repo: ISubjectRepository = SubjectRepository()

    def get_by_id(self, db: Session, id: UUID) -> SubjectResponseDto:
        entity = self._repo.get_by_id(db, id)
        if not entity:
            raise NotFoundException(f"Subject with id {id} not found")
        return SubjectMapper.to_response(entity)

    def get_all(self, db: Session, skip: int = 0, limit: int = 100, search: str | None = None) -> List[SubjectResponseDto]:
        entities = self._repo.get_all(db, skip=skip, limit=limit, search=search) if search else self._repo.get_all(db, skip=skip, limit=limit)
        return [SubjectMapper.to_response(e) for e in entities]

    def create(self, db: Session, payload: SubjectCreateRequestDto) -> SubjectResponseDto:
        existing = self._repo.get_by_code(db, payload.code)
        if existing:
            raise ConflictException(f"Subject with code '{payload.code}' already exists")
        entity = SubjectMapper.to_entity(payload)
        with UnitOfWork(db) as uow:
            self._repo.add(db, entity)
            uow.commit()
        return SubjectMapper.to_response(entity)

    def update(self, db: Session, id: UUID, payload: SubjectUpdateRequestDto) -> SubjectResponseDto:
        entity = self._repo.get_by_id(db, id)
        if not entity:
            raise NotFoundException(f"Subject with id {id} not found")
        if payload.code:
            existing = self._repo.get_by_code(db, payload.code)
            if existing and existing.id != id:
                raise ConflictException(f"Subject with code '{payload.code}' already exists")
        entity = SubjectMapper.to_updated_entity(entity, payload)
        with UnitOfWork(db) as uow:
            self._repo.update(db, entity)
            uow.commit()
        return SubjectMapper.to_response(entity)

    def delete(self, db: Session, id: UUID) -> None:
        entity = self._repo.get_by_id(db, id)
        if not entity:
            raise NotFoundException(f"Subject with id {id} not found")
        with UnitOfWork(db) as uow:
            self._repo.soft_delete(db, entity)
            from app.core.cascade import cascade_on_subject_delete
            cascade_on_subject_delete(db, id)
            uow.commit()
