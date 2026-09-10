from abc import ABC, abstractmethod
from typing import List, Optional
from uuid import UUID
from datetime import date

from sqlalchemy.orm import Session

from app.modules.attendance.Dtos.AttendanceResponseDto import AttendanceResponseDto
from app.modules.attendance.Dtos.AttendanceRequestDto import AttendanceCreateRequestDto, AttendanceUpdateRequestDto
from app.modules.attendance.Dtos.AttendanceSummaryDto import AttendanceSummaryResponseDto
from app.modules.attendance.Dtos.FaceScanBatchResponseDto import FaceScanBatchResponseDto


class IAttendanceService(ABC):

    @abstractmethod
    def get_by_user(self, db: Session, user_id: UUID) -> List[AttendanceResponseDto]:
        pass

    @abstractmethod
    def get_by_id(self, db: Session, record_id: UUID) -> AttendanceResponseDto:
        pass

    @abstractmethod
    def get_by_date(self, db: Session, date: date) -> List[AttendanceResponseDto]:
        pass

    @abstractmethod
    def get_by_date_range(self, db: Session, start_date: date, end_date: date) -> List[AttendanceResponseDto]:
        pass

    @abstractmethod
    def get_summary(
        self, db: Session, program_id: UUID, semester_id: UUID, subject_id: UUID,
        start_date: date, end_date: date,
    ) -> AttendanceSummaryResponseDto:
        pass

    @abstractmethod
    def create(self, db: Session, payload: AttendanceCreateRequestDto) -> AttendanceResponseDto:
        pass

    @abstractmethod
    def update(self, db: Session, record_id: UUID, payload: AttendanceUpdateRequestDto) -> AttendanceResponseDto:
        pass

    @abstractmethod
    def delete(self, db: Session, record_id: UUID) -> None:
        pass

    @abstractmethod
    def get_by_user_with_filters(self, db: Session, user_id: UUID, start_date: Optional[date] = None, end_date: Optional[date] = None, subject_id: Optional[UUID] = None, status: Optional[str] = None, skip: int = 0, limit: int = 100) -> List[AttendanceResponseDto]:
        pass
