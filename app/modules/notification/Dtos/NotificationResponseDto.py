from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel


class NotificationResponseDto(BaseModel):
    id: UUID
    user_id: UUID
    title: str
    body: Optional[str] = None
    type: str
    link: Optional[str] = None
    is_read: bool
    created_date: datetime
    modified_date: datetime

    class Config:
        from_attributes = True
