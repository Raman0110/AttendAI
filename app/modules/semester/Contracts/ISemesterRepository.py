from abc import ABC, abstractmethod
from typing import Optional, List
from uuid import UUID

from sqlalchemy.orm import Session

from app.modules.semester.Semester import Semester


class ISemesterRepository(ABC):

    @abstractmethod
    def get_by_id(self, db: Session, id: UUID) -> Optional[Semester]:
        pass

    @abstractmethod
    def get_all(self, db: Session, skip: int = 0, limit: int = 100) -> List[Semester]:
        pass

    @abstractmethod
    def add(self, db: Session, entity: Semester) -> Semester:
        pass

    @abstractmethod
    def update(self, db: Session, entity: Semester) -> Semester:
        pass

    @abstractmethod
    def soft_delete(self, db: Session, entity: Semester) -> Semester:
        pass

    @abstractmethod
    def get_by_code(self, db: Session, code: str) -> Optional[Semester]:
        pass

    @abstractmethod
    def get_active(self, db: Session) -> List[Semester]:
        pass
