from app.modules.auth.Role import Role
from app.modules.auth.Dtos.RoleRequestDto import RoleCreateRequestDto, RoleUpdateRequestDto
from app.modules.auth.Dtos.RoleResponseDto import RoleResponseDto


class RoleMapper:

    @staticmethod
    def to_entity(dto: RoleCreateRequestDto) -> Role:
        return Role(name=dto.name, description=dto.description)

    @staticmethod
    def to_updated_entity(entity: Role, dto: RoleUpdateRequestDto) -> Role:
        if dto.name is not None:
            entity.name = dto.name
        if dto.description is not None:
            entity.description = dto.description
        return entity

    @staticmethod
    def to_response(entity: Role) -> RoleResponseDto:
        return RoleResponseDto(
            id=entity.id,
            name=entity.name,
            description=entity.description,
            created_at=entity.created_at,
            updated_at=entity.updated_at,
        )
