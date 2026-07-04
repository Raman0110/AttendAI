from typing import Optional
from pydantic import BaseModel, Field


class PermissionCreateRequestDto(BaseModel):
    name: str = Field(..., max_length=100)
    alias: Optional[str] = Field(None, max_length=100)
    description: Optional[str] = Field(None, max_length=255)
    sort_order: Optional[int] = None


class PermissionUpdateRequestDto(BaseModel):
    name: Optional[str] = Field(None, max_length=100)
    alias: Optional[str] = Field(None, max_length=100)
    description: Optional[str] = Field(None, max_length=255)
    sort_order: Optional[int] = None
