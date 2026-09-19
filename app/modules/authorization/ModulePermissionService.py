from typing import List
from uuid import UUID

from sqlalchemy.orm import Session

from app.core.exceptions import ConflictException, NotFoundException
from app.core.unit_of_work import UnitOfWork
from app.modules.authorization.ModulePermissionRepository import ModulePermissionRepository
from app.modules.authorization.Dtos.ModulePermissionRequestDto import ModulePermissionCreateRequestDto
from app.modules.authorization.Dtos.ModulePermissionResponseDto import ModulePermissionResponseDto
from app.modules.authorization.Mappers.ModulePermissionMapper import ModulePermissionMapper


class ModulePermissionService:

    def __init__(self):
        self._repo = ModulePermissionRepository()

    def get_all(self, db: Session) -> List[ModulePermissionResponseDto]:
        items = self._repo.get_all(db)
        return [ModulePermissionMapper.to_response(i) for i in items]

    def get_by_module(self, db: Session, module_id: UUID) -> List[ModulePermissionResponseDto]:
        items = self._repo.get_by_module(db, module_id)
        return [ModulePermissionMapper.to_response(i) for i in items]

    def get_by_id(self, db: Session, mp_id: UUID) -> ModulePermissionResponseDto:
        item = self._repo.get_by_id(db, mp_id)
        if not item:
            raise NotFoundException(f"ModulePermission with id {mp_id} not found")
        return ModulePermissionMapper.to_response(item)

    def create(self, db: Session, payload: ModulePermissionCreateRequestDto) -> ModulePermissionResponseDto:
        existing = self._repo.get_by_module_and_permission(db, payload.module_id, payload.permission_id)
        if existing:
            raise ConflictException("This permission is already assigned to this module")
        item = ModulePermissionMapper.to_entity(payload)
        with UnitOfWork(db) as uow:
            self._repo.add(db, item)
            uow.commit()
        return ModulePermissionMapper.to_response(item)

    def delete(self, db: Session, mp_id: UUID) -> None:
        item = self._repo.get_by_id(db, mp_id)
        if not item:
            raise NotFoundException(f"ModulePermission with id {mp_id} not found")
        with UnitOfWork(db) as uow:
            self._repo.soft_delete(db, item)
            from app.core.cascade import cascade_on_module_permission_delete
            cascade_on_module_permission_delete(db, mp_id)
            uow.commit()
