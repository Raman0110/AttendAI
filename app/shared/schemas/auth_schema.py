from typing import Optional
from uuid import UUID
from datetime import datetime
from pydantic import BaseModel, EmailStr, Field

class UserBase(BaseModel):
    username: str = Field(..., min_length=3, max_length=50)
    email: EmailStr
    full_name: Optional[str] = Field(None, max_length=100)

class UserCreate(UserBase):
    password: str = Field(..., min_length=8)
    role: Optional[str] = Field(None, description="Role name from the roles table (e.g. admin/teacher/student). Defaults to 'student' if omitted.")

class StudentRegister(BaseModel):
    """Schema for student registration"""
    full_name: str = Field(..., min_length=2, max_length=100)
    email: EmailStr
    password: str = Field(..., min_length=8)
    semester_id: UUID
    program_id: UUID

class UserUpdate(BaseModel):
    username: Optional[str] = Field(None, min_length=3, max_length=50)
    email: Optional[EmailStr] = None
    full_name: Optional[str] = Field(None, max_length=100)
    role: Optional[str] = Field(None, description="Role name from the roles table")
    is_active: Optional[bool] = None
    password: Optional[str] = Field(None, min_length=8)

class UserResponse(UserBase):
    id: UUID
    role: Optional[str] = None
    is_active: bool
    is_superuser: bool
    created_at: datetime
    updated_at: datetime
    semester_id: Optional[UUID] = None
    program_id: Optional[UUID] = None

    class Config:
        from_attributes = True

class StudentResponse(BaseModel):
    """Response schema for student"""
    id: UUID
    full_name: str
    email: str
    semester_id: Optional[UUID] = None
    program_id: Optional[UUID] = None
    is_active: bool
    created_at: datetime
    
    class Config:
        from_attributes = True

class UserLogin(BaseModel):
    username: str
    password: str

class StudentLogin(BaseModel):
    """Schema for student login"""
    email: EmailStr
    password: str

class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int

class TokenData(BaseModel):
    user_id: UUID
    username: str
    role: str

class ChangePassword(BaseModel):
    current_password: str
    new_password: str = Field(..., min_length=8)

class ResetPassword(BaseModel):
    email: EmailStr