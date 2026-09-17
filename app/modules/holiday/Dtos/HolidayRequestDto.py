from datetime import date as DateType
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, Field


class HolidayCreateRequestDto(BaseModel):
    date: DateType = Field(..., description="Holiday date YYYY-MM-DD")
    title: str = Field(..., min_length=2, max_length=100)
    description: Optional[str] = Field(None, max_length=500)
    program_id: Optional[UUID] = Field(None, description="Null = institute-wide")
    is_recurring: Optional[bool] = Field(False, description="Recurring yearly")


class HolidayUpdateRequestDto(BaseModel):
    date: Optional[DateType] = None
    title: Optional[str] = Field(None, min_length=2, max_length=100)
    description: Optional[str] = Field(None, max_length=500)
    program_id: Optional[UUID] = None
    is_recurring: Optional[bool] = None
