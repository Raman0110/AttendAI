from abc import ABC, abstractmethod
from typing import List
from uuid import UUID
from datetime import date

from sqlalchemy.orm import Session

from app.modules.class_session.Dtos.ClassSessionRequestDto import ClassSessionCreateRequestDto
from app.modules.class_session.Dtos.ClassSessionResponseDto import ClassSessionResponseDto


class IClassSessionService(ABC):

    @abstractmethod
    def create(self, db: Session, payload: ClassSessionCreateRequestDto) -> ClassSessionResponseDto:
        pass

    @abstractmethod
    def get_by_range(
        self, db: Session, program_id: UUID, semester_id: UUID,
        start_date: date, end_date: date,
    ) -> List[ClassSessionResponseDto]:
        pass

    @abstractmethod
    def delete(self, db: Session, session_id: UUID) -> None:
        pass

    @abstractmethod
    def count_sessions(
        self, db: Session, program_id: UUID, semester_id: UUID,
        start_date: date, end_date: date,
    ) -> int:
        pass