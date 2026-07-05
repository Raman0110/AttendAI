from uuid import UUID
from pydantic import BaseModel


class ModulePermissionCreateRequestDto(BaseModel):
    module_id: UUID
    permission_id: UUID
