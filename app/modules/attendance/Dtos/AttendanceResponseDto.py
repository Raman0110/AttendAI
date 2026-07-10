from datetime import datetime, date, time
from typing import Optional
from uuid import UUID

from pydantic import BaseModel


class AttendanceResponseDto(BaseModel):
    id: UUID
    user_id: UUID
    user_name: Optional[str] = None
    subject_id: UUID
    subject_name: Optional[str] = None
    date: date
    time: time
    status: str
    confidence: Optional[float] = None
    created_at: datetime
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True
