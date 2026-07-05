from typing import Optional, List
from uuid import UUID

from sqlalchemy.orm import Session

from app.core.base_repository import BaseRepository
from app.modules.authorization.ModulePermission import ModulePermission


class ModulePermissionRepository(BaseRepository[ModulePermission]):

    def __init__(self):
        super().__init__(ModulePermission)

    def get_by_module_and_permission(self, db: Session, module_id: UUID, permission_id: UUID) -> Optional[ModulePermission]:
        return (
            db.query(ModulePermission)
            .filter(
                ModulePermission.module_id == module_id,
                ModulePermission.permission_id == permission_id,
                ModulePermission.is_deleted == False,
            )
            .first()
        )

    def get_by_module(self, db: Session, module_id: UUID) -> List[ModulePermission]:
        return (
            db.query(ModulePermission)
            .filter(ModulePermission.module_id == module_id, ModulePermission.is_deleted == False)
            .all()
        )

    def get_by_id(self, db: Session, id: UUID) -> Optional[ModulePermission]:
        return super().get_by_id(db, id)

    def get_all(self, db: Session, skip: int = 0, limit: int = 100) -> List[ModulePermission]:
        return super().get_all(db, skip=skip, limit=limit)

    def add(self, db: Session, entity: ModulePermission) -> ModulePermission:
        return super().add(db, entity)

    def update(self, db: Session, entity: ModulePermission) -> ModulePermission:
        return super().update(db, entity)

    def soft_delete(self, db: Session, entity: ModulePermission) -> ModulePermission:
        return super().soft_delete(db, entity)
