from typing import Optional
from pydantic import BaseModel, Field


class RoleCreateRequestDto(BaseModel):
    name: str = Field(..., min_length=2, max_length=50, pattern=r"^[A-Za-z ]+$")
    description: Optional[str] = Field(None, max_length=255)


class RoleUpdateRequestDto(BaseModel):
    name: Optional[str] = Field(None, min_length=2, max_length=50, pattern=r"^[A-Za-z ]+$")
    description: Optional[str] = Field(None, max_length=255)
