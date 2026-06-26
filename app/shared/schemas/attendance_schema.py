from typing import Optional
from uuid import UUID
from datetime import date, time, datetime
from pydantic import BaseModel, Field, validator

class AttendanceBase(BaseModel):
    student_id: UUID
    date: date
    time: time
    status: str = Field(default="present", pattern="^(present|absent|late|excused)$")
    confidence: Optional[float] = Field(None, ge=0.0, le=1.0)

class AttendanceCreate(AttendanceBase):
    pass

class AttendanceUpdate(BaseModel):
    time: Optional[time] = None
    status: Optional[str] = Field(None, pattern="^(present|absent|late|excused)$")
    confidence: Optional[float] = Field(None, ge=0.0, le=1.0)

class AttendanceResponse(AttendanceBase):
    id: UUID
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True