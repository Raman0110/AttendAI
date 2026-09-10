from abc import ABC, abstractmethod
from typing import Optional, List
from uuid import UUID
from datetime import date

from sqlalchemy.orm import Session

from app.modules.attendance.AttendanceRecord import AttendanceRecord


class IAttendanceRepository(ABC):

    @abstractmethod
    def get_by_id(self, db: Session, id: UUID) -> Optional[AttendanceRecord]:
        pass

    @abstractmethod
    def get_all(self, db: Session, skip: int = 0, limit: int = 100) -> List[AttendanceRecord]:
        pass

    @abstractmethod
    def add(self, db: Session, entity: AttendanceRecord) -> AttendanceRecord:
        pass

    @abstractmethod
    def update(self, db: Session, entity: AttendanceRecord) -> AttendanceRecord:
        pass

    @abstractmethod
    def soft_delete(self, db: Session, entity: AttendanceRecord) -> AttendanceRecord:
        pass

    @abstractmethod
    def get_by_user(self, db: Session, user_id: UUID) -> List[AttendanceRecord]:
        pass

    @abstractmethod
    def get_by_user_and_date(self, db: Session, user_id: UUID, date: date) -> Optional[AttendanceRecord]:
        pass

    @abstractmethod
    def get_by_user_and_date_and_subject(self, db: Session, user_id: UUID, date: date, subject_id: UUID) -> Optional[AttendanceRecord]:
        pass

    @abstractmethod
    def get_by_date(self, db: Session, date: date) -> List[AttendanceRecord]:
        pass

    @abstractmethod
    def get_by_date_range(self, db: Session, start_date: date, end_date: date) -> List[AttendanceRecord]:
        pass

    @abstractmethod
    def get_today(self, db: Session) -> List[AttendanceRecord]:
        pass

    @abstractmethod
    def get_by_date_with_filters(
        self, db: Session, date: date,
        program_id: Optional[UUID] = None,
        semester_id: Optional[UUID] = None,
        subject_id: Optional[UUID] = None,
    ) -> List[AttendanceRecord]:
        pass

    @abstractmethod
    def get_by_date_range_with_filters(
        self, db: Session, start_date: date, end_date: date,
        program_id: Optional[UUID] = None,
        semester_id: Optional[UUID] = None,
        subject_id: Optional[UUID] = None,
    ) -> List[AttendanceRecord]:
        pass

    @abstractmethod
    def get_by_user_with_filters(self, db: Session, user_id: UUID, start_date: Optional[date] = None, end_date: Optional[date] = None, subject_id: Optional[UUID] = None, status: Optional[str] = None, skip: int = 0, limit: int = 100) -> List[AttendanceRecord]:
        pass
