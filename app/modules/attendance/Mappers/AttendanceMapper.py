from app.modules.attendance.AttendanceRecord import AttendanceRecord
from app.modules.attendance.Dtos.AttendanceRequestDto import AttendanceCreateRequestDto, AttendanceUpdateRequestDto
from app.modules.attendance.Dtos.AttendanceResponseDto import AttendanceResponseDto


class AttendanceMapper:

    @staticmethod
    def to_entity(dto: AttendanceCreateRequestDto) -> AttendanceRecord:
        return AttendanceRecord(
            user_id=dto.user_id,
            date=dto.date,
            time=dto.time,
            status=dto.status,
            confidence=dto.confidence,
        )

    @staticmethod
    def to_updated_entity(entity: AttendanceRecord, dto: AttendanceUpdateRequestDto) -> AttendanceRecord:
        if dto.time is not None:
            entity.time = dto.time
        if dto.status is not None:
            entity.status = dto.status
        if dto.confidence is not None:
            entity.confidence = dto.confidence
        return entity

    @staticmethod
    def to_response(entity: AttendanceRecord) -> AttendanceResponseDto:
        return AttendanceResponseDto(
            id=entity.id,
            user_id=entity.user_id,
            user_name=entity.user.full_name if entity.user else None,
            date=entity.date,
            time=entity.time,
            status=entity.status,
            confidence=entity.confidence,
            created_at=entity.created_at,
            updated_at=entity.updated_at,
        )
