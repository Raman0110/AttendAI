from typing import List
from uuid import UUID

from sqlalchemy.orm import Session

from app.core.exceptions import ConflictException, NotFoundException
from app.core.unit_of_work import UnitOfWork
from app.modules.auth.Contracts.IRoleService import IRoleService
from app.modules.auth.Contracts.IRoleRepository import IRoleRepository
from app.modules.auth.Dtos.RoleRequestDto import RoleCreateRequestDto, RoleUpdateRequestDto
from app.modules.auth.Dtos.RoleResponseDto import RoleResponseDto
from app.modules.auth.Mappers.RoleMapper import RoleMapper
from app.modules.auth.RoleRepository import RoleRepository


class RoleService(IRoleService):

    def __init__(self):
        self._repo: IRoleRepository = RoleRepository()

    def get_all(self, db: Session, search: str | None = None) -> List[RoleResponseDto]:
        roles = self._repo.get_all(db, search=search) if search else self._repo.get_all(db)
        return [RoleMapper.to_response(r) for r in roles]

    def get_by_id(self, db: Session, role_id: UUID) -> RoleResponseDto:
        role = self._repo.get_by_id(db, role_id)
        if not role:
            raise NotFoundException(f"Role with id {role_id} not found")
        return RoleMapper.to_response(role)

    def create(self, db: Session, payload: RoleCreateRequestDto) -> RoleResponseDto:
        # Deleted = gone: only active rows block.
        if self._repo.get_by_name(db, payload.name):
            raise ConflictException(f"Role '{payload.name}' already exists")

        role = RoleMapper.to_entity(payload)
        with UnitOfWork(db) as uow:
            self._repo.add(db, role)
            uow.commit()
        return RoleMapper.to_response(role)

    def update(self, db: Session, role_id: UUID, payload: RoleUpdateRequestDto) -> RoleResponseDto:
        role = self._repo.get_by_id(db, role_id)
        if not role:
            raise NotFoundException(f"Role with id {role_id} not found")

        if payload.name:
            existing = self._repo.get_by_name(db, payload.name)
            if existing and existing.id != role_id:
                raise ConflictException(f"Role '{payload.name}' already exists")

        role = RoleMapper.to_updated_entity(role, payload)
        with UnitOfWork(db) as uow:
            self._repo.update(db, role)
            uow.commit()
        return RoleMapper.to_response(role)

    def delete(self, db: Session, role_id: UUID) -> None:
        role = self._repo.get_by_id(db, role_id)
        if not role:
            raise NotFoundException(f"Role with id {role_id} not found")
        with UnitOfWork(db) as uow:
            self._repo.soft_delete(db, role)
            from app.core.cascade import cascade_on_role_delete
            cascade_on_role_delete(db, role_id)
            uow.commit()
