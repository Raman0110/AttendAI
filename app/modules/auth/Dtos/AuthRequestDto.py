from typing import Optional
from uuid import UUID

from pydantic import BaseModel, EmailStr, Field


class UserCreateRequestDto(BaseModel):
    username: str = Field(..., min_length=3, max_length=50, pattern=r"^[A-Za-z0-9_.-]+$")
    email: EmailStr
    full_name: str = Field(..., min_length=2, max_length=100, pattern=r"^[A-Za-z ]+$")
    password: str = Field(..., min_length=8)
    role: Optional[str] = Field(None, description="Role name from the roles table")
    program_id: Optional[UUID] = None
    semester_id: Optional[UUID] = None
    phone_number: Optional[str] = Field(None, max_length=50, pattern=r"^\+?[0-9 ]+$")
    parent_number: Optional[str] = Field(None, max_length=50, pattern=r"^\+?[0-9 ]+$")
    parent_email: Optional[EmailStr] = None


class UserLoginRequestDto(BaseModel):
    username: str
    password: str


class FaceLoginRequestDto(BaseModel):
    image_base64: str = Field(..., description="Base64 JPEG without data: prefix")


class ChangePasswordRequestDto(BaseModel):
    current_password: str
    new_password: str = Field(..., min_length=8)


class UserUpdateRequestDto(BaseModel):
    username: Optional[str] = Field(None, min_length=3, max_length=50, pattern=r"^[A-Za-z0-9_.-]+$")
    email: Optional[EmailStr] = None
    full_name: Optional[str] = Field(None, min_length=2, max_length=100, pattern=r"^[A-Za-z ]+$")
    role: Optional[str] = None
    is_active: Optional[bool] = None
    program_id: Optional[UUID] = None
    semester_id: Optional[UUID] = None
    phone_number: Optional[str] = Field(None, max_length=50, pattern=r"^\+?[0-9 ]+$")
    parent_number: Optional[str] = Field(None, max_length=50, pattern=r"^\+?[0-9 ]+$")
    parent_email: Optional[EmailStr] = None
