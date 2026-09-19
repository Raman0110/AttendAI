from typing import List
from uuid import UUID

from sqlalchemy.orm import Session

from app.core.exceptions import ConflictException, NotFoundException
from app.core.unit_of_work import UnitOfWork
from app.modules.authorization.ModuleRepository import ModuleRepository
from app.modules.authorization.Dtos.ModuleRequestDto import ModuleCreateRequestDto, ModuleUpdateRequestDto
from app.modules.authorization.Dtos.ModuleResponseDto import ModuleResponseDto
from app.modules.authorization.Mappers.ModuleMapper import ModuleMapper


class ModuleService:

    def __init__(self):
        self._repo = ModuleRepository()

    def get_all(self, db: Session) -> List[ModuleResponseDto]:
        modules = self._repo.get_all(db)
        return [ModuleMapper.to_response(m) for m in modules]

    def get_by_id(self, db: Session, module_id: UUID) -> ModuleResponseDto:
        module = self._repo.get_by_id(db, module_id)
        if not module:
            raise NotFoundException(f"Module with id {module_id} not found")
        return ModuleMapper.to_response(module)

    def create(self, db: Session, payload: ModuleCreateRequestDto) -> ModuleResponseDto:
        # Deleted = gone: only active rows block.
        if self._repo.get_by_name(db, payload.name):
            raise ConflictException(f"Module '{payload.name}' already exists")
        module = ModuleMapper.to_entity(payload)
        with UnitOfWork(db) as uow:
            self._repo.add(db, module)
            uow.commit()
        return ModuleMapper.to_response(module)

    def update(self, db: Session, module_id: UUID, payload: ModuleUpdateRequestDto) -> ModuleResponseDto:
        module = self._repo.get_by_id(db, module_id)
        if not module:
            raise NotFoundException(f"Module with id {module_id} not found")
        if payload.name:
            existing = self._repo.get_by_name(db, payload.name)
            if existing and existing.id != module_id:
                raise ConflictException(f"Module '{payload.name}' already exists")
        module = ModuleMapper.to_updated_entity(module, payload)
        with UnitOfWork(db) as uow:
            self._repo.update(db, module)
            uow.commit()
        return ModuleMapper.to_response(module)

    def delete(self, db: Session, module_id: UUID) -> None:
        module = self._repo.get_by_id(db, module_id)
        if not module:
            raise NotFoundException(f"Module with id {module_id} not found")
        with UnitOfWork(db) as uow:
            self._repo.soft_delete(db, module)
            from app.core.cascade import cascade_on_module_delete
            cascade_on_module_delete(db, module_id)
            uow.commit()
