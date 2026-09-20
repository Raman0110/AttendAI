from datetime import time
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, Field


class ScheduleSlotCreateRequestDto(BaseModel):
    program_id: UUID
    semester_id: UUID
    subject_id: UUID
    teacher_id: UUID
    day_of_week: int = Field(..., ge=0, le=6, description="0=Monday ... 6=Sunday")
    start_time: time
    end_time: time


class ScheduleSlotUpdateRequestDto(BaseModel):
    subject_id: Optional[UUID] = None
    teacher_id: Optional[UUID] = None
    day_of_week: Optional[int] = Field(None, ge=0, le=6)
    start_time: Optional[time] = None
    end_time: Optional[time] = None
