from app.modules.class_schedule.ClassScheduleSlot import ClassScheduleSlot
from app.modules.class_schedule.Dtos.ScheduleSlotRequestDto import ScheduleSlotCreateRequestDto, ScheduleSlotUpdateRequestDto
from app.modules.class_schedule.Dtos.ScheduleSlotResponseDto import ScheduleSlotResponseDto


class ScheduleSlotMapper:

    @staticmethod
    def to_entity(dto: ScheduleSlotCreateRequestDto) -> ClassScheduleSlot:
        return ClassScheduleSlot(
            program_id=dto.program_id,
            semester_id=dto.semester_id,
            subject_id=dto.subject_id,
            teacher_id=dto.teacher_id,
            day_of_week=dto.day_of_week,
            start_time=dto.start_time,
            end_time=dto.end_time,
        )

    @staticmethod
    def to_updated_entity(entity: ClassScheduleSlot, dto: ScheduleSlotUpdateRequestDto) -> ClassScheduleSlot:
        if dto.subject_id is not None:
            entity.subject_id = dto.subject_id
        if dto.teacher_id is not None:
            entity.teacher_id = dto.teacher_id
        if dto.day_of_week is not None:
            entity.day_of_week = dto.day_of_week
        if dto.start_time is not None:
            entity.start_time = dto.start_time
        if dto.end_time is not None:
            entity.end_time = dto.end_time
        return entity

    @staticmethod
    def to_response(entity: ClassScheduleSlot) -> ScheduleSlotResponseDto:
        teacher = getattr(entity, "teacher", None)
        return ScheduleSlotResponseDto(
            id=entity.id,
            program_id=entity.program_id,
            program_name=entity.program.name if entity.program else None,
            semester_id=entity.semester_id,
            semester_name=entity.semester.name if entity.semester else None,
            subject_id=entity.subject_id,
            subject_name=entity.subject.name if entity.subject else None,
            teacher_id=entity.teacher_id,
            teacher_name=(teacher.full_name or teacher.username) if teacher else None,
            day_of_week=entity.day_of_week,
            start_time=entity.start_time,
            end_time=entity.end_time,
            is_active=entity.is_active,
            created_date=entity.created_date,
        )
