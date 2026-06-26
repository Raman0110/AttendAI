from uuid import UUID
from typing import List
from sqlalchemy.orm import Session
from app.core.exceptions import ConflictException, NotFoundException
from app.core.unit_of_work import UnitOfWork
from app.api.repositories.role_repository import RoleRepository
from app.models.role import Role
from app.shared.schemas.role_schema import RoleCreate, RoleUpdate


class RoleService:
    def __init__(self):
        self._repo = RoleRepository()

    def get_all(self, db: Session, skip: int = 0, limit: int = 100) -> List[Role]:
        return self._repo.get_all(db, skip=skip, limit=limit)

    def get_by_id(self, db: Session, role_id: UUID) -> Role:
        role = self._repo.get_by_id(db, role_id)
        if not role:
            raise NotFoundException(f"Role with id {role_id} not found")
        return role

    def create(self, db: Session, payload: RoleCreate) -> Role:
        if self._repo.exists(db, name=payload.name):
            raise ConflictException(f"Role '{payload.name}' already exists")

        role = Role(name=payload.name, description=payload.description)
        with UnitOfWork(db) as uow:
            self._repo.add(db, role)
            uow.commit()
        return role

    def update(self, db: Session, role_id: UUID, payload: RoleUpdate) -> Role:
        role = self.get_by_id(db, role_id)
        if payload.name:
            existing = self._repo.get_by_name(db, payload.name)
            if existing and existing.id != role.id:
                raise ConflictException(f"Role '{payload.name}' already exists")
            role.name = payload.name
        if payload.description is not None:
            role.description = payload.description

        with UnitOfWork(db) as uow:
            self._repo.update(db, role)
            uow.commit()

        return role

    def delete(self, db: Session, role_id: UUID) -> None:
        role = self.get_by_id(db, role_id)
        with UnitOfWork(db) as uow:
            self._repo.soft_delete(db, role)
            uow.commit()
