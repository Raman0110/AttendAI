from typing import Optional
from uuid import UUID
from datetime import date

from pydantic import BaseModel, Field


class ClassSessionCreateRequestDto(BaseModel):
    program_id: UUID
    semester_id: UUID
    subject_id: UUID
    date: date
    topic: Optional[str] = Field(None, max_length=200)


class ClassSessionStartRequestDto(BaseModel):
    program_id: UUID
    semester_id: UUID
    subject_id: UUID


class ClassSessionBulkCreateRequestDto(BaseModel):
    sessions: list[ClassSessionCreateRequestDto]
