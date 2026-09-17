from datetime import date as DateType, datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel


class HolidayResponseDto(BaseModel):
    id: UUID
    date: DateType
    title: str
    description: Optional[str] = None
    program_id: Optional[UUID] = None
    program_name: Optional[str] = None
    is_recurring: bool
    is_active: bool
    created_date: datetime
    modified_date: datetime

    class Config:
        from_attributes = True
