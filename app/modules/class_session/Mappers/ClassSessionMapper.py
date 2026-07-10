from app.modules.class_session.ClassSession import ClassSession
from app.modules.class_session.Dtos.ClassSessionRequestDto import ClassSessionCreateRequestDto
from app.modules.class_session.Dtos.ClassSessionResponseDto import ClassSessionResponseDto


class ClassSessionMapper:

    @staticmethod
    def to_entity(dto: ClassSessionCreateRequestDto) -> ClassSession:
        return ClassSession(
            program_id=dto.program_id,
            semester_id=dto.semester_id,
            date=dto.date,
            topic=dto.topic,
        )

    @staticmethod
    def to_response(entity: ClassSession) -> ClassSessionResponseDto:
        return ClassSessionResponseDto(
            id=entity.id,
            program_id=entity.program_id,
            program_name=entity.program.name if entity.program else None,
            semester_id=entity.semester_id,
            semester_name=entity.semester.name if entity.semester else None,
            date=entity.date,
            topic=entity.topic,
            created_at=entity.created_at,
            updated_at=entity.updated_at,
        )