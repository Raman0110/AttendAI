from typing import Optional
from uuid import UUID
from pydantic import BaseModel, Field


class SemesterCreateRequestDto(BaseModel):
    name: str = Field(..., max_length=100)
    code: str = Field(..., max_length=20)
    description: Optional[str] = Field(None, max_length=255)
    sort_order: Optional[int] = None
    program_id: Optional[UUID] = None


class SemesterUpdateRequestDto(BaseModel):
    name: Optional[str] = Field(None, max_length=100)
    code: Optional[str] = Field(None, max_length=20)
    description: Optional[str] = Field(None, max_length=255)
    sort_order: Optional[int] = None
    program_id: Optional[UUID] = None
