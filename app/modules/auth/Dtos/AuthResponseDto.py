from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel


class TokenData(BaseModel):
    user_id: UUID
    username: str
    role: str


class UserResponseDto(BaseModel):
    id: UUID
    username: str
    email: str
    full_name: Optional[str] = None
    phone_number: Optional[str] = None
    parent_number: Optional[str] = None
    parent_email: Optional[str] = None
    role: Optional[str] = None
    is_active: bool
    is_superuser: bool
    created_at: datetime
    updated_at: datetime
    semester_id: Optional[UUID] = None
    program_id: Optional[UUID] = None

    class Config:
        from_attributes = True


class TokenResponseDto(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int
