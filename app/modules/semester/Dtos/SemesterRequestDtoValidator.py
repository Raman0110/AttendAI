from app.modules.semester.Dtos.SemesterRequestDto import SemesterCreateRequestDto, SemesterUpdateRequestDto


class SemesterRequestDtoValidator:

    @staticmethod
    def validate_create(dto: SemesterCreateRequestDto) -> list[str]:
        errors = []
        if not dto.name.strip():
            errors.append("Name is required")
        if not dto.code.strip():
            errors.append("Code is required")
        return errors

    @staticmethod
    def validate_update(dto: SemesterUpdateRequestDto) -> list[str]:
        errors = []
        if dto.code is not None and not dto.code.strip():
            errors.append("Code cannot be empty")
        return errors
