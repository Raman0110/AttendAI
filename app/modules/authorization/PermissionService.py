from typing import List
from uuid import UUID

from sqlalchemy.orm import Session

from app.core.exceptions import ConflictException, NotFoundException
from app.core.unit_of_work import UnitOfWork
from app.modules.authorization.PermissionRepository import PermissionRepository
from app.modules.authorization.Dtos.PermissionRequestDto import PermissionCreateRequestDto, PermissionUpdateRequestDto
from app.modules.authorization.Dtos.PermissionResponseDto import PermissionResponseDto
from app.modules.authorization.Mappers.PermissionMapper import PermissionMapper


class PermissionService:

    def __init__(self):
        self._repo = PermissionRepository()

    def get_all(self, db: Session) -> List[PermissionResponseDto]:
        permissions = self._repo.get_all(db)
        return [PermissionMapper.to_response(p) for p in permissions]

    def get_by_id(self, db: Session, permission_id: UUID) -> PermissionResponseDto:
        permission = self._repo.get_by_id(db, permission_id)
        if not permission:
            raise NotFoundException(f"Permission with id {permission_id} not found")
        return PermissionMapper.to_response(permission)

    def create(self, db: Session, payload: PermissionCreateRequestDto) -> PermissionResponseDto:
        # Deleted = gone: only active rows block.
        if self._repo.get_by_name(db, payload.name):
            raise ConflictException(f"Permission '{payload.name}' already exists")
        permission = PermissionMapper.to_entity(payload)
        with UnitOfWork(db) as uow:
            self._repo.add(db, permission)
            uow.commit()
        return PermissionMapper.to_response(permission)

    def update(self, db: Session, permission_id: UUID, payload: PermissionUpdateRequestDto) -> PermissionResponseDto:
        permission = self._repo.get_by_id(db, permission_id)
        if not permission:
            raise NotFoundException(f"Permission with id {permission_id} not found")
        if payload.name:
            existing = self._repo.get_by_name(db, payload.name)
            if existing and existing.id != permission_id:
                raise ConflictException(f"Permission '{payload.name}' already exists")
        permission = PermissionMapper.to_updated_entity(permission, payload)
        with UnitOfWork(db) as uow:
            self._repo.update(db, permission)
            uow.commit()
        return PermissionMapper.to_response(permission)

    def delete(self, db: Session, permission_id: UUID) -> None:
        permission = self._repo.get_by_id(db, permission_id)
        if not permission:
            raise NotFoundException(f"Permission with id {permission_id} not found")
        with UnitOfWork(db) as uow:
            self._repo.soft_delete(db, permission)
            from app.core.cascade import cascade_on_permission_delete
            cascade_on_permission_delete(db, permission_id)
            uow.commit()
