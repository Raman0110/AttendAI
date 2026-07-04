from abc import ABC, abstractmethod
from typing import Optional, List
from uuid import UUID

from sqlalchemy.orm import Session

from app.modules.auth.User import User


class IAuthRepository(ABC):

    @abstractmethod
    def get_by_id(self, db: Session, id: UUID) -> Optional[User]:
        pass

    @abstractmethod
    def get_all(self, db: Session, skip: int = 0, limit: int = 100) -> List[User]:
        pass

    @abstractmethod
    def add(self, db: Session, entity: User) -> User:
        pass

    @abstractmethod
    def update(self, db: Session, entity: User) -> User:
        pass

    @abstractmethod
    def soft_delete(self, db: Session, entity: User) -> User:
        pass

    @abstractmethod
    def get_by_username(self, db: Session, username: str) -> Optional[User]:
        pass

    @abstractmethod
    def get_by_email(self, db: Session, email: str) -> Optional[User]:
        pass

    @abstractmethod
    def get_active_users(self, db: Session) -> List[User]:
        pass
