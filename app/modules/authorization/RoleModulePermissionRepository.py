from typing import Optional, List
from uuid import UUID

from sqlalchemy.orm import Session

from app.core.base_repository import BaseRepository
from app.modules.authorization.RoleModulePermission import RoleModulePermission


class RoleModulePermissionRepository(BaseRepository[RoleModulePermission]):

    def __init__(self):
        super().__init__(RoleModulePermission)

    def get_by_role(self, db: Session, role_id: UUID) -> List[RoleModulePermission]:
        return (
            db.query(RoleModulePermission)
            .filter(RoleModulePermission.role_id == role_id, RoleModulePermission.is_deleted == False)
            .all()
        )

    def get_by_role_and_mp(self, db: Session, role_id: UUID, module_permission_id: UUID) -> Optional[RoleModulePermission]:
        return (
            db.query(RoleModulePermission)
            .filter(
                RoleModulePermission.role_id == role_id,
                RoleModulePermission.module_permission_id == module_permission_id,
                RoleModulePermission.is_deleted == False,
            )
            .first()
        )

    def get_by_id(self, db: Session, id: UUID) -> Optional[RoleModulePermission]:
        return super().get_by_id(db, id)

    def get_all(self, db: Session, skip: int = 0, limit: int = 100) -> List[RoleModulePermission]:
        return super().get_all(db, skip=skip, limit=limit)

    def add(self, db: Session, entity: RoleModulePermission) -> RoleModulePermission:
        return super().add(db, entity)

    def update(self, db: Session, entity: RoleModulePermission) -> RoleModulePermission:
        return super().update(db, entity)

    def soft_delete(self, db: Session, entity: RoleModulePermission) -> RoleModulePermission:
        return super().soft_delete(db, entity)
