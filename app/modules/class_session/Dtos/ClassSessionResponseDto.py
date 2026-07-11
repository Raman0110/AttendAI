from datetime import datetime, date
from typing import Optional
from uuid import UUID

from pydantic import BaseModel


class ClassSessionResponseDto(BaseModel):
    id: UUID
    program_id: UUID
    program_name: Optional[str] = None
    semester_id: UUID
    semester_name: Optional[str] = None
    subject_id: UUID
    subject_name: Optional[str] = None
    teacher_id: UUID
    teacher_name: Optional[str] = None
    date: date
    topic: Optional[str] = None
    started_at: datetime
    ended_at: Optional[datetime] = None
    created_at: datetime
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True
