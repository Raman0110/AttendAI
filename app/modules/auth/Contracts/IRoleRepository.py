from abc import ABC, abstractmethod
from typing import Optional, List
from uuid import UUID

from sqlalchemy.orm import Session

from app.modules.auth.Role import Role


class IRoleRepository(ABC):

    @abstractmethod
    def get_by_id(self, db: Session, id: UUID) -> Optional[Role]:
        pass

    @abstractmethod
    def get_all(self, db: Session, skip: int = 0, limit: int = 100) -> List[Role]:
        pass

    @abstractmethod
    def add(self, db: Session, entity: Role) -> Role:
        pass

    @abstractmethod
    def update(self, db: Session, entity: Role) -> Role:
        pass

    @abstractmethod
    def soft_delete(self, db: Session, entity: Role) -> Role:
        pass

    @abstractmethod
    def get_by_name(self, db: Session, name: str) -> Optional[Role]:
        pass
