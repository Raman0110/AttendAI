from abc import ABC, abstractmethod
from typing import List
from uuid import UUID

from sqlalchemy.orm import Session

from app.modules.subject.Dtos.SubjectRequestDto import SubjectCreateRequestDto, SubjectUpdateRequestDto
from app.modules.subject.Dtos.SubjectResponseDto import SubjectResponseDto


class ISubjectService(ABC):

    @abstractmethod
    def get_by_id(self, db: Session, id: UUID) -> SubjectResponseDto:
        pass

    @abstractmethod
    def get_all(self, db: Session, skip: int = 0, limit: int = 100) -> List[SubjectResponseDto]:
        pass

    @abstractmethod
    def create(self, db: Session, payload: SubjectCreateRequestDto) -> SubjectResponseDto:
        pass

    @abstractmethod
    def update(self, db: Session, id: UUID, payload: SubjectUpdateRequestDto) -> SubjectResponseDto:
        pass

    @abstractmethod
    def delete(self, db: Session, id: UUID) -> None:
        pass
