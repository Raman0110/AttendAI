from typing import Optional
from uuid import UUID
from sqlalchemy.orm import Session
from app.core.base_repository import BaseRepository
from app.models.role import Role


class RoleRepository(BaseRepository[Role]):
    def __init__(self):
        super().__init__(Role)

    def get_by_name(self, db: Session, name: str) -> Optional[Role]:
        return (
            db.query(Role)
            .filter(Role.name == name, Role.is_deleted == False)
            .first()
        )
