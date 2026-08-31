from typing import Optional
from uuid import UUID
from datetime import date, time as dt_time

from pydantic import BaseModel, Field


class AttendanceCreateRequestDto(BaseModel):
    user_id: UUID
    subject_id: UUID
    date: date
    time: dt_time
    status: str = Field(default="present", pattern="^(present|absent|late)$")
    confidence: Optional[float] = Field(None, ge=0.0, le=1.0)
    program_id: Optional[UUID] = None
    semester_id: Optional[UUID] = None


class AttendanceUpdateRequestDto(BaseModel):
    subject_id: Optional[UUID] = None
    time: Optional[dt_time] = None
    status: Optional[str] = Field(None, pattern="^(present|absent|late)$")
    confidence: Optional[float] = Field(None, ge=0.0, le=1.0)
