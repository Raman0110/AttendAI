from app.modules.authorization.Permission import Permission
from app.modules.authorization.Dtos.PermissionRequestDto import PermissionCreateRequestDto, PermissionUpdateRequestDto
from app.modules.authorization.Dtos.PermissionResponseDto import PermissionResponseDto


class PermissionMapper:

    @staticmethod
    def to_entity(dto: PermissionCreateRequestDto) -> Permission:
        return Permission(
            name=dto.name,
            alias=dto.alias,
            description=dto.description,
            sort_order=dto.sort_order,
        )

    @staticmethod
    def to_updated_entity(entity: Permission, dto: PermissionUpdateRequestDto) -> Permission:
        if dto.name is not None:
            entity.name = dto.name
        if dto.alias is not None:
            entity.alias = dto.alias
        if dto.description is not None:
            entity.description = dto.description
        if dto.sort_order is not None:
            entity.sort_order = dto.sort_order
        return entity

    @staticmethod
    def to_response(entity: Permission) -> PermissionResponseDto:
        return PermissionResponseDto(
            id=entity.id,
            name=entity.name,
            alias=entity.alias,
            description=entity.description,
            sort_order=entity.sort_order,
            is_active=entity.is_active,
            created_date=entity.created_date,
            modified_date=entity.modified_date,
        )
