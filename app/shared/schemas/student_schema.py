from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, EmailStr


class StudentBase(BaseModel):
    roll_number: str
    full_name: str
    class_name: Optional[str] = None
    email: Optional[EmailStr] = None


class StudentCreate(StudentBase):
    pass


class StudentUpdate(BaseModel):
    full_name: Optional[str] = None
    class_name: Optional[str] = None
    email: Optional[EmailStr] = None


class StudentResponse(StudentBase):
    id: UUID  # UUID instead of int
    created_at: datetime
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True