from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel


class PermissionResponseDto(BaseModel):
    id: UUID
    name: str
    alias: Optional[str] = None
    description: Optional[str] = None
    sort_order: Optional[int] = None
    is_active: bool
    created_date: datetime
    modified_date: datetime

    class Config:
        from_attributes = True
