from abc import ABC, abstractmethod
from typing import List
from uuid import UUID

from sqlalchemy.orm import Session

from app.modules.program_semester.Dtos.ProgramSemesterResponseDto import ProgramSemesterResponseDto


class IProgramSemesterService(ABC):

    @abstractmethod
    def get_by_program(self, db: Session, program_id: UUID) -> List[ProgramSemesterResponseDto]:
        pass

    @abstractmethod
    def bulk_assign(self, db: Session, program_id: UUID, semester_ids: List[UUID]) -> List[ProgramSemesterResponseDto]:
        pass

    @abstractmethod
    def unassign(self, db: Session, assignment_id: UUID) -> None:
        pass

    @abstractmethod
    def clear(self, db: Session, program_id: UUID) -> None:
        pass