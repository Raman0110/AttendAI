from abc import ABC, abstractmethod
from typing import List, Optional
from uuid import UUID
from datetime import date, datetime

from sqlalchemy.orm import Session

from app.modules.class_session.ClassSession import ClassSession


class IClassSessionRepository(ABC):

    @abstractmethod
    def get_by_id(self, db: Session, id: UUID) -> Optional[ClassSession]:
        pass

    @abstractmethod
    def get_all(self, db: Session, skip: int = 0, limit: int = 100) -> List[ClassSession]:
        pass

    @abstractmethod
    def add(self, db: Session, entity: ClassSession) -> ClassSession:
        pass

    @abstractmethod
    def update(self, db: Session, entity: ClassSession) -> ClassSession:
        pass

    @abstractmethod
    def soft_delete(self, db: Session, entity: ClassSession) -> ClassSession:
        pass

    @abstractmethod
    def get_by_program_semester_date_range(
        self, db: Session, program_id: UUID, semester_id: UUID,
        start_date: date, end_date: date,
    ) -> List[ClassSession]:
        pass

    @abstractmethod
    def count_by_program_semester_date_range(
        self, db: Session, program_id: UUID, semester_id: UUID,
        start_date: date, end_date: date,
    ) -> int:
        pass

    @abstractmethod
    def get_active(
        self, db: Session, program_id: UUID, semester_id: UUID, subject_id: UUID, session_date: date,
    ) -> Optional[ClassSession]:
        pass

    @abstractmethod
    def get_by_program_semester_subject_date(
        self, db: Session, program_id: UUID, semester_id: UUID, subject_id: UUID, session_date: date,
    ) -> Optional[ClassSession]:
        pass

    @abstractmethod
    def count_ended_by_program_semester_subject_date_range(
        self, db: Session, program_id: UUID, semester_id: UUID, subject_id: UUID,
        start_date: date, end_date: date,
    ) -> int:
        pass
