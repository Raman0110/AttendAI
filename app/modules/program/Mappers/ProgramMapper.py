from app.modules.program.Program import Program
from app.modules.program.Dtos.ProgramRequestDto import ProgramCreateRequestDto, ProgramUpdateRequestDto
from app.modules.program.Dtos.ProgramResponseDto import ProgramResponseDto


class ProgramMapper:

    @staticmethod
    def to_entity(dto: ProgramCreateRequestDto) -> Program:
        return Program(
            name=dto.name,
            code=dto.code,
            description=dto.description,
            sort_order=dto.sort_order,
            is_active=True,
        )

    @staticmethod
    def to_updated_entity(entity: Program, dto: ProgramUpdateRequestDto) -> Program:
        if dto.name is not None:
            entity.name = dto.name
        if dto.code is not None:
            entity.code = dto.code
        if dto.description is not None:
            entity.description = dto.description
        if dto.sort_order is not None:
            entity.sort_order = dto.sort_order
        return entity

    @staticmethod
    def to_response(entity: Program) -> ProgramResponseDto:
        return ProgramResponseDto(
            id=entity.id,
            name=entity.name,
            code=entity.code,
            description=entity.description,
            sort_order=entity.sort_order,
            is_active=entity.is_active,
            created_date=entity.created_date,
            modified_date=entity.modified_date,
        )
