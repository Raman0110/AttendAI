from app.modules.auth.User import User
from app.modules.auth.Dtos.AuthRequestDto import UserCreateRequestDto, UserUpdateRequestDto
from app.modules.auth.Dtos.AuthResponseDto import UserResponseDto


class AuthMapper:

    @staticmethod
    def to_user_response(entity: User) -> UserResponseDto:
        return UserResponseDto(
            id=entity.id,
            username=entity.username,
            email=entity.email,
            full_name=entity.full_name,
            phone_number=entity.phone_number,
            parent_number=entity.parent_number,
            parent_email=entity.parent_email,
            role=entity.role,
            is_active=entity.is_active,
            is_superuser=entity.is_superuser,
            created_at=entity.created_at,
            updated_at=entity.updated_at,
            semester_id=entity.semester_id,
            program_id=entity.program_id,
        )

    @staticmethod
    def apply_update(entity: User, dto: UserUpdateRequestDto) -> User:
        if dto.username is not None:
            entity.username = dto.username
        if dto.email is not None:
            entity.email = str(dto.email)
        if dto.full_name is not None:
            entity.full_name = dto.full_name
        if dto.is_active is not None:
            entity.is_active = dto.is_active
        if dto.phone_number is not None:
            phone = dto.phone_number.strip() if dto.phone_number else None
            entity.phone_number = phone or None
        if dto.parent_number is not None:
            entity.parent_number = dto.parent_number
        if dto.parent_email is not None:
            entity.parent_email = str(dto.parent_email)
        if dto.program_id is not None:
            entity.program_id = dto.program_id
        if dto.semester_id is not None:
            entity.semester_id = dto.semester_id
        return entity
