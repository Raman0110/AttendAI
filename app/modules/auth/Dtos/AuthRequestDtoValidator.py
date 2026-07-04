from app.modules.auth.Dtos.AuthRequestDto import UserCreateRequestDto, UserLoginRequestDto


class AuthRequestDtoValidator:

    @staticmethod
    def validate_user_create(dto: UserCreateRequestDto) -> list[str]:
        errors = []
        if not dto.username.strip():
            errors.append("Username is required")
        if not dto.full_name.strip():
            errors.append("Full name is required")
        return errors

    @staticmethod
    def validate_login(dto: UserLoginRequestDto) -> list[str]:
        errors = []
        if not dto.username.strip():
            errors.append("Username is required")
        if not dto.password:
            errors.append("Password is required")
        return errors
