from typing import Optional
from pydantic import BaseModel, Field


class SubjectCreateRequestDto(BaseModel):
    name: str = Field(..., min_length=2, max_length=100, pattern=r"^[A-Za-z ]+$")
    code: str = Field(..., min_length=2, max_length=20, pattern=r"^[A-Z0-9]+$")
    description: Optional[str] = Field(None, max_length=255)
    duration: int = Field(default=0, ge=0)


class SubjectUpdateRequestDto(BaseModel):
    name: Optional[str] = Field(None, min_length=2, max_length=100, pattern=r"^[A-Za-z ]+$")
    code: Optional[str] = Field(None, min_length=2, max_length=20, pattern=r"^[A-Z0-9]+$")
    description: Optional[str] = Field(None, max_length=255)
    duration: Optional[int] = Field(None, ge=0)
