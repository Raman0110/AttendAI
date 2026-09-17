from typing import Optional
from pydantic import BaseModel, Field


class ProgramCreateRequestDto(BaseModel):
    name: str = Field(..., min_length=2, max_length=100, pattern=r"^[A-Za-z ]+$")
    code: str = Field(..., min_length=2, max_length=20, pattern=r"^[A-Z0-9]+$")
    description: Optional[str] = Field(None, max_length=255)
    sort_order: Optional[int] = None


class ProgramUpdateRequestDto(BaseModel):
    name: Optional[str] = Field(None, min_length=2, max_length=100, pattern=r"^[A-Za-z ]+$")
    code: Optional[str] = Field(None, min_length=2, max_length=20, pattern=r"^[A-Z0-9]+$")
    description: Optional[str] = Field(None, max_length=255)
    sort_order: Optional[int] = None
