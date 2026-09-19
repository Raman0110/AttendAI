from abc import ABC, abstractmethod
from typing import List
from uuid import UUID

from sqlalchemy.orm import Session

from app.modules.program_semester_subject.Dtos.ProgramSemesterSubjectResponseDto import ProgramSemesterSubjectResponseDto


class IProgramSemesterSubjectService(ABC):

    @abstractmethod
    def get_by_program(self, db: Session, program_id: UUID) -> List[ProgramSemesterSubjectResponseDto]:
        pass

    @abstractmethod
    def get_by_program_semester(self, db: Session, program_id: UUID, semester_id: UUID) -> List[ProgramSemesterSubjectResponseDto]:
        pass

    @abstractmethod
    def bulk_assign(self, db: Session, program_id: UUID, semester_id: UUID, subject_ids: List[UUID]) -> List[ProgramSemesterSubjectResponseDto]:
        pass

    @abstractmethod
    def unassign(self, db: Session, mapping_id: UUID) -> None:
        pass

    @abstractmethod
    def clear_semester(self, db: Session, program_id: UUID, semester_id: UUID) -> None:
        pass
