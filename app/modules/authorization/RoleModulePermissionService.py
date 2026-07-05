from typing import List
from uuid import UUID

from sqlalchemy.orm import Session

from app.core.exceptions import ConflictException, NotFoundException
from app.core.unit_of_work import UnitOfWork
from app.modules.authorization.RoleModulePermissionRepository import RoleModulePermissionRepository
from app.modules.authorization.Dtos.RoleModulePermissionRequestDto import RoleModulePermissionCreateRequestDto
from app.modules.authorization.Dtos.RoleModulePermissionResponseDto import RoleModulePermissionResponseDto
from app.modules.authorization.Mappers.RoleModulePermissionMapper import RoleModulePermissionMapper


class RoleModulePermissionService:

    def __init__(self):
        self._repo = RoleModulePermissionRepository()

    def get_by_role(self, db: Session, role_id: UUID) -> List[RoleModulePermissionResponseDto]:
        items = self._repo.get_by_role(db, role_id)
        return [RoleModulePermissionMapper.to_response(i) for i in items]

    def get_by_id(self, db: Session, rmp_id: UUID) -> RoleModulePermissionResponseDto:
        item = self._repo.get_by_id(db, rmp_id)
        if not item:
            raise NotFoundException(f"RoleModulePermission with id {rmp_id} not found")
        return RoleModulePermissionMapper.to_response(item)

    def create(self, db: Session, payload: RoleModulePermissionCreateRequestDto) -> RoleModulePermissionResponseDto:
        existing = self._repo.get_by_role_and_mp(db, payload.role_id, payload.module_permission_id)
        if existing:
            raise ConflictException("This module permission is already assigned to this role")
        item = RoleModulePermissionMapper.to_entity(payload)
        with UnitOfWork(db) as uow:
            self._repo.add(db, item)
            uow.commit()
        return RoleModulePermissionMapper.to_response(item)

    def delete(self, db: Session, rmp_id: UUID) -> None:
        item = self._repo.get_by_id(db, rmp_id)
        if not item:
            raise NotFoundException(f"RoleModulePermission with id {rmp_id} not found")
        with UnitOfWork(db) as uow:
            self._repo.soft_delete(db, item)
            uow.commit()
