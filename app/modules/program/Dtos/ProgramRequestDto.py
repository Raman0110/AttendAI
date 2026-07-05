from typing import Optional
from pydantic import BaseModel, Field


class ProgramCreateRequestDto(BaseModel):
    name: str = Field(..., max_length=100)
    code: str = Field(..., max_length=20)
    description: Optional[str] = Field(None, max_length=255)
    sort_order: Optional[int] = None


class ProgramUpdateRequestDto(BaseModel):
    name: Optional[str] = Field(None, max_length=100)
    code: Optional[str] = Field(None, max_length=20)
    description: Optional[str] = Field(None, max_length=255)
    sort_order: Optional[int] = None
