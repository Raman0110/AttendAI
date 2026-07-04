from typing import Optional, List
from uuid import UUID

from sqlalchemy.orm import Session

from app.core.base_repository import BaseRepository
from app.modules.authorization.Module import Module


class ModuleRepository(BaseRepository[Module]):

    def __init__(self):
        super().__init__(Module)

    def get_by_name(self, db: Session, name: str) -> Optional[Module]:
        return db.query(Module).filter(Module.name == name, Module.is_deleted == False).first()

    def get_by_id(self, db: Session, id: UUID) -> Optional[Module]:
        return super().get_by_id(db, id)

    def get_all(self, db: Session, skip: int = 0, limit: int = 100) -> List[Module]:
        return super().get_all(db, skip=skip, limit=limit)

    def add(self, db: Session, entity: Module) -> Module:
        return super().add(db, entity)

    def update(self, db: Session, entity: Module) -> Module:
        return super().update(db, entity)

    def soft_delete(self, db: Session, entity: Module) -> Module:
        return super().soft_delete(db, entity)
