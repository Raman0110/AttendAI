from app.modules.attendance.Dtos.AttendanceRequestDto import AttendanceCreateRequestDto, AttendanceUpdateRequestDto


class AttendanceRequestDtoValidator:

    @staticmethod
    def validate_create(dto: AttendanceCreateRequestDto) -> list[str]:
        errors = []
        valid_statuses = ["present", "absent", "late"]
        if dto.status not in valid_statuses:
            errors.append(f"Status must be one of: {', '.join(valid_statuses)}")
        return errors

    @staticmethod
    def validate_update(dto: AttendanceUpdateRequestDto) -> list[str]:
        errors = []
        if dto.status is not None:
            valid_statuses = ["present", "absent", "late"]
            if dto.status not in valid_statuses:
                errors.append(f"Status must be one of: {', '.join(valid_statuses)}")
        return errors
