from app.modules.authorization.RoleModulePermission import RoleModulePermission
from app.modules.authorization.Dtos.RoleModulePermissionRequestDto import RoleModulePermissionCreateRequestDto
from app.modules.authorization.Dtos.RoleModulePermissionResponseDto import RoleModulePermissionResponseDto


class RoleModulePermissionMapper:

    @staticmethod
    def to_entity(dto: RoleModulePermissionCreateRequestDto) -> RoleModulePermission:
        return RoleModulePermission(
            role_id=dto.role_id,
            module_permission_id=dto.module_permission_id,
        )

    @staticmethod
    def to_response(entity: RoleModulePermission) -> RoleModulePermissionResponseDto:
        return RoleModulePermissionResponseDto(
            id=entity.id,
            role_id=entity.role_id,
            module_permission_id=entity.module_permission_id,
            is_active=entity.is_active,
            created_date=entity.created_date,
            modified_date=entity.modified_date,
        )
