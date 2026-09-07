from abc import ABC, abstractmethod
from typing import List, Optional
from uuid import UUID
from datetime import date

from sqlalchemy.orm import Session

from app.modules.class_session.Dtos.ClassSessionRequestDto import ClassSessionCreateRequestDto, ClassSessionStartRequestDto
from app.modules.class_session.Dtos.ClassSessionResponseDto import ClassSessionResponseDto


class IClassSessionService(ABC):

    @abstractmethod
    def create(self, db: Session, payload: ClassSessionCreateRequestDto, teacher_id: UUID) -> ClassSessionResponseDto:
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

    @abstractmethod
    def start_session(
        self, db: Session, payload: ClassSessionStartRequestDto, teacher_id: UUID
    ) -> ClassSessionResponseDto:
        pass

    @abstractmethod
    def end_session(self, db: Session, session_id: UUID) -> Optional[ClassSessionResponseDto]:
        pass

    @abstractmethod
    def get_active_session(
        self, db: Session, program_id: UUID, semester_id: UUID, subject_id: UUID, session_date: date
    ) -> Optional[ClassSessionResponseDto]:
        pass

    @abstractmethod
    def count_ended_sessions(
        self, db: Session, program_id: UUID, semester_id: UUID, subject_id: UUID,
        start_date: date, end_date: date,
    ) -> int:
        pass
