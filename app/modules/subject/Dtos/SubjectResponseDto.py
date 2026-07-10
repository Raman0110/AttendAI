from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel


class SubjectResponseDto(BaseModel):
    id: UUID
    name: str
    code: str
    description: Optional[str] = None
    duration: int = 0
    created_at: datetime
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True
