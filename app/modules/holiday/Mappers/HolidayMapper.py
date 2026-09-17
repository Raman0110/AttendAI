from typing import Optional

from app.modules.holiday.Holiday import Holiday
from app.modules.holiday.Dtos.HolidayRequestDto import HolidayCreateRequestDto, HolidayUpdateRequestDto
from app.modules.holiday.Dtos.HolidayResponseDto import HolidayResponseDto


class HolidayMapper:

    @staticmethod
    def to_entity(dto: HolidayCreateRequestDto) -> Holiday:
        return Holiday(
            date=dto.date,
            title=dto.title.strip(),
            description=dto.description.strip() if dto.description else None,
            program_id=dto.program_id,
            is_recurring=bool(dto.is_recurring),
            is_active=True,
        )

    @staticmethod
    def to_updated_entity(entity: Holiday, dto: HolidayUpdateRequestDto) -> Holiday:
        if dto.date is not None:
            entity.date = dto.date
        if dto.title is not None:
            entity.title = dto.title.strip()
        if dto.description is not None:
            entity.description = dto.description.strip() if dto.description else None
        if dto.program_id is not None:
            entity.program_id = dto.program_id
        # Allow clearing program_id to None via explicit update: if dto has attribute and caller wants null, they send null – handled above only if not None.
        # To clear, frontend should send program_id = null which will be caught; we need to allow None clearing explicitly.
        # So check if dto.model_fields_set contains program_id
        if "program_id" in dto.model_fields_set and dto.program_id is None:
            entity.program_id = None
        if dto.is_recurring is not None:
            entity.is_recurring = bool(dto.is_recurring)
        return entity

    @staticmethod
    def to_response(entity: Holiday) -> HolidayResponseDto:
        program_name: Optional[str] = None
        try:
            if getattr(entity, "program", None) is not None and getattr(entity.program, "name", None):
                program_name = entity.program.name
        except Exception:
            program_name = None
        return HolidayResponseDto(
            id=entity.id,
            date=entity.date,
            title=entity.title,
            description=entity.description,
            program_id=entity.program_id,
            program_name=program_name,
            is_recurring=bool(entity.is_recurring),
            is_active=bool(entity.is_active),
            created_date=entity.created_date,
            modified_date=entity.modified_date,
        )
