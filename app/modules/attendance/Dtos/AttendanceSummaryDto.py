from datetime import date
from typing import Optional
from uuid import UUID

from pydantic import BaseModel


class AttendanceSummaryDto(BaseModel):
    user_id: UUID
    user_name: Optional[str] = None
    total_days: int = 0
    present_days: int = 0
    late_days: int = 0
    absent_days: int = 0
    percentage: float = 0.0


class AttendanceSummaryResponseDto(BaseModel):
    program_id: UUID
    program_name: Optional[str] = None
    semester_id: UUID
    semester_name: Optional[str] = None
    subject_id: UUID
    subject_name: Optional[str] = None
    start_date: date
    end_date: date
    total_class_days: int
    students: list[AttendanceSummaryDto]