from typing import Optional
from uuid import UUID

from pydantic import BaseModel, EmailStr, Field, model_validator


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

    @model_validator(mode="after")
    def check_parent_for_student(self):
        role = (self.role or "").strip().lower()
        if role == "student":
            if not self.parent_number or not str(self.parent_number).strip():
                raise ValueError("Parent phone number is required for student role")
            if not self.parent_email or not str(self.parent_email).strip():
                raise ValueError("Parent email is required for student role")
        return self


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

    @model_validator(mode="after")
    def check_parent_for_student(self):
        role = (self.role or "").strip().lower()
        if role == "student":
            # For updates, only validate if parent fields are explicitly provided
            if self.parent_number is not None and not str(self.parent_number).strip():
                raise ValueError("Parent phone number is required for student role")
            if self.parent_email is not None and not str(self.parent_email).strip():
                raise ValueError("Parent email is required for student role")
            # If both are None (not in payload), let service check existing user
        return self
