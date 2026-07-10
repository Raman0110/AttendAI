from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel


class TeacherAssignmentResponseDto(BaseModel):
    id: UUID
    teacher_id: UUID
    teacher_name: Optional[str] = None
    program_id: UUID
    program_name: Optional[str] = None
    semester_id: UUID
    semester_name: Optional[str] = None
    subject_id: UUID
    subject_name: Optional[str] = None
    is_active: bool
    created_date: datetime

    class Config:
        from_attributes = True
