from app.modules.class_session.ClassSession import ClassSession
from app.modules.class_session.Dtos.ClassSessionRequestDto import ClassSessionCreateRequestDto
from app.modules.class_session.Dtos.ClassSessionResponseDto import ClassSessionResponseDto


class ClassSessionMapper:

    @staticmethod
    def to_entity(dto: ClassSessionCreateRequestDto, teacher_id=None) -> ClassSession:
        from datetime import datetime
        # Use provided teacher_id or generate a fallback (will be set by service)
        # started_at is required NOT NULL; default to now combined with dto.date for consistency
        now = datetime.now()
        started_at = datetime.combine(dto.date, now.time()) if dto.date else now
        return ClassSession(
            program_id=dto.program_id,
            semester_id=dto.semester_id,
            subject_id=dto.subject_id,
            teacher_id=teacher_id,
            date=dto.date,
            topic=dto.topic,
            started_at=started_at,
            ended_at=None,
        )

    @staticmethod
    def to_response(entity: ClassSession) -> ClassSessionResponseDto:
        return ClassSessionResponseDto(
            id=entity.id,
            program_id=entity.program_id,
            program_name=entity.program.name if entity.program else None,
            semester_id=entity.semester_id,
            semester_name=entity.semester.name if entity.semester else None,
            subject_id=entity.subject_id,
            subject_name=entity.subject.name if entity.subject else None,
            teacher_id=entity.teacher_id,
            teacher_name=entity.teacher.full_name if entity.teacher else None,
            date=entity.date,
            topic=entity.topic,
            started_at=entity.started_at,
            ended_at=entity.ended_at,
            created_at=entity.created_at,
            updated_at=entity.updated_at,
        )
