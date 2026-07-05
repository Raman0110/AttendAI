from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel


class RoleModulePermissionResponseDto(BaseModel):
    id: UUID
    role_id: UUID
    module_permission_id: UUID
    is_active: bool
    created_date: datetime
    modified_date: datetime

    class Config:
        from_attributes = True
