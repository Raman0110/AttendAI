from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel


class ProgramBase(BaseModel):
    name: str
    code: str
    description: Optional[str] = None
    sort_order: Optional[int] = None


class ProgramCreate(ProgramBase):
    pass


class ProgramUpdate(BaseModel):
    name: Optional[str] = None
    code: Optional[str] = None
    description: Optional[str] = None
    sort_order: Optional[int] = None


class ProgramResponse(ProgramBase):
    id: UUID
    created_date: datetime
    modified_date: datetime
    is_active: bool
    is_deleted: bool

    class Config:
        from_attributes = True
