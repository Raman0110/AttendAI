from typing import Optional, List
from uuid import UUID

from sqlalchemy.orm import Session

from app.core.base_repository import BaseRepository
from app.modules.authorization.Permission import Permission


class PermissionRepository(BaseRepository[Permission]):

    def __init__(self):
        super().__init__(Permission)

    def get_by_name(self, db: Session, name: str) -> Optional[Permission]:
        return db.query(Permission).filter(Permission.name == name, Permission.is_deleted == False).first()

    def get_by_id(self, db: Session, id: UUID) -> Optional[Permission]:
        return super().get_by_id(db, id)

    def get_all(self, db: Session, skip: int = 0, limit: int = 100) -> List[Permission]:
        return super().get_all(db, skip=skip, limit=limit)

    def add(self, db: Session, entity: Permission) -> Permission:
        return super().add(db, entity)

    def update(self, db: Session, entity: Permission) -> Permission:
        return super().update(db, entity)

    def soft_delete(self, db: Session, entity: Permission) -> Permission:
        return super().soft_delete(db, entity)
