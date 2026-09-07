from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel


class EmailSettingResponseDto(BaseModel):
    id: UUID
    provider: str
    server: str
    port: int
    sender_name: str
    sender_email: str
    username: str
    password: str = ""
    created_at: datetime
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True