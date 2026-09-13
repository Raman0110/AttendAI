from typing import Optional, List
from uuid import UUID

from sqlalchemy.orm import Session

from app.core.base_repository import BaseRepository
from app.modules.auth.Contracts.IRoleRepository import IRoleRepository
from app.modules.auth.Role import Role


class RoleRepository(BaseRepository[Role], IRoleRepository):

    def __init__(self):
        super().__init__(Role)

    def get_by_name(self, db: Session, name: str) -> Optional[Role]:
        return (
            db.query(Role)
            .filter(Role.name == name, Role.is_deleted == False)
            .first()
        )

    def get_by_id(self, db: Session, id: UUID) -> Optional[Role]:
        return super().get_by_id(db, id)

    def get_all(self, db: Session, skip: int = 0, limit: int = 100, search: Optional[str] = None) -> List[Role]:
        if search:
            return (
                db.query(Role)
                .filter(Role.is_deleted == False, Role.name.ilike(f"%{search}%"))
                .offset(skip)
                .limit(limit)
                .all()
            )
        return super().get_all(db, skip=skip, limit=limit)

    def count(self, db: Session, search: Optional[str] = None) -> int:
        from sqlalchemy import func
        q = db.query(func.count(Role.id)).filter(Role.is_deleted == False)
        if search:
            q = q.filter(Role.name.ilike(f"%{search}%"))
        return q.scalar() or 0

    def add(self, db: Session, entity: Role) -> Role:
        return super().add(db, entity)

    def update(self, db: Session, entity: Role) -> Role:
        return super().update(db, entity)

    def soft_delete(self, db: Session, entity: Role) -> Role:
        return super().soft_delete(db, entity)
