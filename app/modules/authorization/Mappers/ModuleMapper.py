from app.modules.authorization.Module import Module
from app.modules.authorization.Dtos.ModuleRequestDto import ModuleCreateRequestDto, ModuleUpdateRequestDto
from app.modules.authorization.Dtos.ModuleResponseDto import ModuleResponseDto


class ModuleMapper:

    @staticmethod
    def to_entity(dto: ModuleCreateRequestDto) -> Module:
        return Module(
            name=dto.name,
            alias=dto.alias,
            description=dto.description,
            sort_order=dto.sort_order,
        )

    @staticmethod
    def to_updated_entity(entity: Module, dto: ModuleUpdateRequestDto) -> Module:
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
    def to_response(entity: Module) -> ModuleResponseDto:
        return ModuleResponseDto(
            id=entity.id,
            name=entity.name,
            alias=entity.alias,
            description=entity.description,
            sort_order=entity.sort_order,
            is_active=entity.is_active,
            created_date=entity.created_date,
            modified_date=entity.modified_date,
        )
