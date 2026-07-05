from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel


class SemesterResponseDto(BaseModel):
    id: UUID
    name: str
    code: str
    description: Optional[str] = None
    sort_order: Optional[int] = None
    is_active: bool
    program_id: Optional[UUID] = None
    program_name: Optional[str] = None
    created_date: datetime
    modified_date: datetime

    class Config:
        from_attributes = True
