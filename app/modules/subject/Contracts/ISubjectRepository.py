from abc import ABC, abstractmethod
from typing import Optional, List
from uuid import UUID

from sqlalchemy.orm import Session

from app.modules.subject.Subject import Subject


class ISubjectRepository(ABC):

    @abstractmethod
    def get_by_id(self, db: Session, id: UUID) -> Optional[Subject]:
        pass

    @abstractmethod
    def get_all(self, db: Session, skip: int = 0, limit: int = 100) -> List[Subject]:
        pass

    @abstractmethod
    def add(self, db: Session, entity: Subject) -> Subject:
        pass

    @abstractmethod
    def update(self, db: Session, entity: Subject) -> Subject:
        pass

    @abstractmethod
    def soft_delete(self, db: Session, entity: Subject) -> Subject:
        pass

    @abstractmethod
    def get_by_code(self, db: Session, code: str) -> Optional[Subject]:
        pass
