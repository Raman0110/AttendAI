from uuid import UUID
from pydantic import BaseModel


class RoleModulePermissionCreateRequestDto(BaseModel):
    role_id: UUID
    module_permission_id: UUID
