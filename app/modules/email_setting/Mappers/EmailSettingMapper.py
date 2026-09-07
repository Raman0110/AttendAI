from app.modules.email_setting.EmailSetting import EmailSetting
from app.modules.email_setting.Dtos.EmailSettingRequestDto import EmailSettingUpdateRequestDto
from app.modules.email_setting.Dtos.EmailSettingResponseDto import EmailSettingResponseDto

PASSWORD_PLACEHOLDER = "********"


class EmailSettingMapper:

    @staticmethod
    def to_response(entity: EmailSetting) -> EmailSettingResponseDto:
        return EmailSettingResponseDto(
            id=entity.id,
            provider=entity.provider or "",
            server=entity.server or "",
            port=entity.port or 587,
            sender_name=entity.sender_name or "",
            sender_email=entity.sender_email or "",
            username=entity.username or "",
            password=PASSWORD_PLACEHOLDER if entity.password else "",
            created_at=entity.created_at,
            updated_at=entity.updated_at,
        )

    @staticmethod
    def apply(entity: EmailSetting, dto: EmailSettingUpdateRequestDto) -> EmailSetting:
        if dto.provider is not None:
            entity.provider = dto.provider.strip() if isinstance(dto.provider, str) else dto.provider
        if dto.server is not None:
            entity.server = dto.server.strip()
        if dto.port is not None:
            entity.port = dto.port
        if dto.sender_name is not None:
            entity.sender_name = dto.sender_name
        if dto.sender_email is not None:
            entity.sender_email = str(dto.sender_email).strip()
        if dto.username is not None:
            entity.username = dto.username.strip()
        if dto.password is not None and dto.password != PASSWORD_PLACEHOLDER:
            entity.password = dto.password.strip()
        return entity