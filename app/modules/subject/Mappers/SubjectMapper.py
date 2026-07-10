from app.modules.subject.Subject import Subject
from app.modules.subject.Dtos.SubjectRequestDto import SubjectCreateRequestDto, SubjectUpdateRequestDto
from app.modules.subject.Dtos.SubjectResponseDto import SubjectResponseDto


class SubjectMapper:

    @staticmethod
    def to_entity(dto: SubjectCreateRequestDto) -> Subject:
        return Subject(
            name=dto.name,
            code=dto.code,
            description=dto.description,
            duration=dto.duration,
        )

    @staticmethod
    def to_updated_entity(entity: Subject, dto: SubjectUpdateRequestDto) -> Subject:
        if dto.name is not None:
            entity.name = dto.name
        if dto.code is not None:
            entity.code = dto.code
        if dto.description is not None:
            entity.description = dto.description
        if dto.duration is not None:
            entity.duration = dto.duration
        return entity

    @staticmethod
    def to_response(entity: Subject) -> SubjectResponseDto:
        return SubjectResponseDto(
            id=entity.id,
            name=entity.name,
            code=entity.code,
            description=entity.description,
            duration=entity.duration,
            created_at=entity.created_at,
            updated_at=entity.updated_at,
        )
