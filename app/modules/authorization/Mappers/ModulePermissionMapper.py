from app.modules.authorization.ModulePermission import ModulePermission
from app.modules.authorization.Dtos.ModulePermissionRequestDto import ModulePermissionCreateRequestDto
from app.modules.authorization.Dtos.ModulePermissionResponseDto import ModulePermissionResponseDto


class ModulePermissionMapper:

    @staticmethod
    def to_entity(dto: ModulePermissionCreateRequestDto) -> ModulePermission:
        return ModulePermission(
            module_id=dto.module_id,
            permission_id=dto.permission_id,
        )

    @staticmethod
    def to_response(entity: ModulePermission) -> ModulePermissionResponseDto:
        return ModulePermissionResponseDto(
            id=entity.id,
            module_id=entity.module_id,
            permission_id=entity.permission_id,
            is_active=entity.is_active,
            created_date=entity.created_date,
            modified_date=entity.modified_date,
        )
