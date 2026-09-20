from datetime import datetime, time
from typing import Optional
from uuid import UUID

from pydantic import BaseModel


class ScheduleSlotResponseDto(BaseModel):
    id: UUID
    program_id: UUID
    program_name: Optional[str] = None
    semester_id: UUID
    semester_name: Optional[str] = None
    subject_id: UUID
    subject_name: Optional[str] = None
    teacher_id: UUID
    teacher_name: Optional[str] = None
    day_of_week: int
    start_time: time
    end_time: time
    is_active: bool
    created_date: datetime

    class Config:
        from_attributes = True
