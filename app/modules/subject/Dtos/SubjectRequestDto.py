from typing import Optional
from pydantic import BaseModel, Field


class SubjectCreateRequestDto(BaseModel):
    name: str = Field(..., max_length=100)
    code: str = Field(..., max_length=20)
    description: Optional[str] = Field(None, max_length=255)
    duration: int = Field(default=0, ge=0)


class SubjectUpdateRequestDto(BaseModel):
    name: Optional[str] = Field(None, max_length=100)
    code: Optional[str] = Field(None, max_length=20)
    description: Optional[str] = Field(None, max_length=255)
    duration: Optional[int] = Field(None, ge=0)
