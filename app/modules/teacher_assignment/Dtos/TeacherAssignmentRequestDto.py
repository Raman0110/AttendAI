from typing import Optional
from uuid import UUID

from pydantic import BaseModel


class TeacherAssignmentCreateRequestDto(BaseModel):
    teacher_id: UUID
    program_id: UUID
    semester_id: UUID
    subject_id: UUID


class TeacherAssignmentUpdateRequestDto(BaseModel):
    program_id: Optional[UUID] = None
    semester_id: Optional[UUID] = None
    subject_id: Optional[UUID] = None


class BulkAssignRequestDto(BaseModel):
    assignments: list[TeacherAssignmentCreateRequestDto]
