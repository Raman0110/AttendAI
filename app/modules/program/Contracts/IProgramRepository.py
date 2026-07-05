from abc import ABC, abstractmethod
from typing import Optional, List
from uuid import UUID

from sqlalchemy.orm import Session

from app.modules.program.Program import Program


class IProgramRepository(ABC):

    @abstractmethod
    def get_by_id(self, db: Session, id: UUID) -> Optional[Program]:
        pass

    @abstractmethod
    def get_all(self, db: Session, skip: int = 0, limit: int = 100) -> List[Program]:
        pass

    @abstractmethod
    def add(self, db: Session, entity: Program) -> Program:
        pass

    @abstractmethod
    def update(self, db: Session, entity: Program) -> Program:
        pass

    @abstractmethod
    def soft_delete(self, db: Session, entity: Program) -> Program:
        pass

    @abstractmethod
    def get_by_code(self, db: Session, code: str) -> Optional[Program]:
        pass

    @abstractmethod
    def get_active(self, db: Session) -> List[Program]:
        pass
