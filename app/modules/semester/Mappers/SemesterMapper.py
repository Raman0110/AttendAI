from app.modules.semester.Semester import Semester
from app.modules.semester.Dtos.SemesterRequestDto import SemesterCreateRequestDto, SemesterUpdateRequestDto
from app.modules.semester.Dtos.SemesterResponseDto import SemesterResponseDto


class SemesterMapper:

    @staticmethod
    def to_entity(dto: SemesterCreateRequestDto) -> Semester:
        return Semester(
            name=dto.name,
            code=dto.code,
            description=dto.description,
            sort_order=dto.sort_order,
            program_id=dto.program_id,
            is_active=True,
        )

    @staticmethod
    def to_updated_entity(entity: Semester, dto: SemesterUpdateRequestDto) -> Semester:
        if dto.name is not None:
            entity.name = dto.name
        if dto.code is not None:
            entity.code = dto.code
        if dto.description is not None:
            entity.description = dto.description
        if dto.sort_order is not None:
            entity.sort_order = dto.sort_order
        if dto.program_id is not None:
            entity.program_id = dto.program_id
        return entity

    @staticmethod
    def to_response(entity: Semester) -> SemesterResponseDto:
        return SemesterResponseDto(
            id=entity.id,
            name=entity.name,
            code=entity.code,
            description=entity.description,
            sort_order=entity.sort_order,
            is_active=entity.is_active,
            program_id=entity.program_id,
            program_name=entity.program.name if entity.program else None,
            created_date=entity.created_date,
            modified_date=entity.modified_date,
        )
