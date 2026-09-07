from typing import Optional

from pydantic import BaseModel, EmailStr, Field


class EmailSettingUpdateRequestDto(BaseModel):
    provider: Optional[str] = Field(None, max_length=50)
    server: Optional[str] = Field(None, max_length=255)
    port: Optional[int] = Field(None, ge=1, le=65535)
    sender_name: Optional[str] = Field(None, max_length=255)
    sender_email: Optional[EmailStr] = None
    username: Optional[str] = Field(None, max_length=255)
    password: Optional[str] = Field(None, max_length=512)


class TestEmailRequestDto(BaseModel):
    to_email: EmailStr
    subject: Optional[str] = Field(None, max_length=200)
    message: Optional[str] = Field(None, max_length=5000)
    settings: Optional[EmailSettingUpdateRequestDto] = None