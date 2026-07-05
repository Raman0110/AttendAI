from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel


class ModulePermissionResponseDto(BaseModel):
    id: UUID
    module_id: UUID
    permission_id: UUID
    is_active: bool
    created_date: datetime
    modified_date: datetime

    class Config:
        from_attributes = True
