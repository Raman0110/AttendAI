from abc import ABC, abstractmethod
from typing import List
from uuid import UUID

from sqlalchemy.orm import Session

from app.modules.semester.Dtos.SemesterResponseDto import SemesterResponseDto
from app.modules.semester.Dtos.SemesterRequestDto import SemesterCreateRequestDto, SemesterUpdateRequestDto


class ISemesterService(ABC):

    @abstractmethod
    def get_all(self, db: Session) -> List[SemesterResponseDto]:
        pass

    @abstractmethod
    def get_active(self, db: Session) -> List[SemesterResponseDto]:
        pass

    @abstractmethod
    def get_by_id(self, db: Session, semester_id: UUID) -> SemesterResponseDto:
        pass

    @abstractmethod
    def create(self, db: Session, payload: SemesterCreateRequestDto) -> SemesterResponseDto:
        pass

    @abstractmethod
    def update(self, db: Session, semester_id: UUID, payload: SemesterUpdateRequestDto) -> SemesterResponseDto:
        pass

    @abstractmethod
    def delete(self, db: Session, semester_id: UUID) -> None:
        pass
