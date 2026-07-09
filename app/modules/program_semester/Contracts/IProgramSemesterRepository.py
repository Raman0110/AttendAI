from abc import ABC, abstractmethod
from typing import List, Optional
from uuid import UUID

from sqlalchemy.orm import Session

from app.modules.program_semester.ProgramSemester import ProgramSemester


class IProgramSemesterRepository(ABC):

    @abstractmethod
    def get_by_id(self, db: Session, id: UUID) -> Optional[ProgramSemester]:
        pass

    @abstractmethod
    def get_by_program(self, db: Session, program_id: UUID) -> List[ProgramSemester]:
        pass

    @abstractmethod
    def get_by_program_semester(self, db: Session, program_id: UUID, semester_id: UUID) -> Optional[ProgramSemester]:
        pass

    @abstractmethod
    def get_all(self, db: Session, skip: int = 0, limit: int = 100) -> List[ProgramSemester]:
        pass

    @abstractmethod
    def add(self, db: Session, entity: ProgramSemester) -> ProgramSemester:
        pass

    @abstractmethod
    def soft_delete(self, db: Session, entity: ProgramSemester) -> ProgramSemester:
        pass