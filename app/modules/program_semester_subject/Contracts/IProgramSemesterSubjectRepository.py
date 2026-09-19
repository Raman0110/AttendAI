from abc import ABC, abstractmethod
from typing import List, Optional
from uuid import UUID

from sqlalchemy.orm import Session

from app.modules.program_semester_subject.ProgramSemesterSubject import ProgramSemesterSubject


class IProgramSemesterSubjectRepository(ABC):

    @abstractmethod
    def get_by_id(self, db: Session, id: UUID) -> Optional[ProgramSemesterSubject]:
        pass

    @abstractmethod
    def get_by_program(self, db: Session, program_id: UUID) -> List[ProgramSemesterSubject]:
        pass

    @abstractmethod
    def get_by_program_semester(self, db: Session, program_id: UUID, semester_id: UUID) -> List[ProgramSemesterSubject]:
        pass

    @abstractmethod
    def get_by_triple(self, db: Session, program_id: UUID, semester_id: UUID, subject_id: UUID) -> Optional[ProgramSemesterSubject]:
        pass

    @abstractmethod
    def add(self, db: Session, entity: ProgramSemesterSubject) -> ProgramSemesterSubject:
        pass

    @abstractmethod
    def soft_delete(self, db: Session, entity: ProgramSemesterSubject) -> ProgramSemesterSubject:
        pass
