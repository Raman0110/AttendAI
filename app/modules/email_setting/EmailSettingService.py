from typing import Optional

from sqlalchemy.orm import Session

from app.core.email_client import EmailClient, SmtpConfig
from app.core.exceptions import BadRequestException
from app.core.unit_of_work import UnitOfWork
from app.modules.email_setting.Contracts.IEmailSettingRepository import IEmailSettingRepository
from app.modules.email_setting.Contracts.IEmailSettingService import IEmailSettingService
from app.modules.email_setting.Dtos.EmailSettingRequestDto import EmailSettingUpdateRequestDto, TestEmailRequestDto
from app.modules.email_setting.Dtos.EmailSettingResponseDto import EmailSettingResponseDto
from app.modules.email_setting.EmailSetting import EmailSetting
from app.modules.email_setting.EmailSettingRepository import EmailSettingRepository
from app.modules.email_setting.Mappers.EmailSettingMapper import EmailSettingMapper


class EmailSettingService(IEmailSettingService):

    def __init__(self):
        self._repo: IEmailSettingRepository = EmailSettingRepository()

    def _ensure_singleton(self, db: Session) -> EmailSetting:
        entity = self._repo.get_singleton(db)
        if entity:
            return entity
        entity = EmailSetting()
        with UnitOfWork(db) as uow:
            self._repo.add(db, entity)
            uow.commit()
        return entity

    def _to_client(self, setting: EmailSetting) -> EmailClient:
        config = SmtpConfig(
            server=setting.server or "",
            port=setting.port or 587,
            username=setting.username or "",
            password=setting.password or "",
            sender_email=setting.sender_email or "",
            sender_name=setting.sender_name or "",
        )
        return EmailClient(config)

    def _assert_configured(self, setting: EmailSetting) -> None:
        if not setting.server or not setting.sender_email:
            raise BadRequestException("Email settings are not configured")

    def get(self, db: Session) -> EmailSettingResponseDto:
        entity = self._ensure_singleton(db)
        return EmailSettingMapper.to_response(entity)

    def save(self, db: Session, payload: EmailSettingUpdateRequestDto) -> EmailSettingResponseDto:
        entity = self._ensure_singleton(db)
        entity = EmailSettingMapper.apply(entity, payload)
        with UnitOfWork(db) as uow:
            self._repo.update(db, entity)
            uow.commit()
        return EmailSettingMapper.to_response(entity)

    def send(
        self,
        db: Session,
        to_email: str,
        subject: str,
        body_text: str = "",
        body_html: Optional[str] = None,
    ) -> None:
        setting = self._ensure_singleton(db)
        self._assert_configured(setting)
        client = self._to_client(setting)
        client.send(to_email, subject, body_text, body_html)

    def test(self, db: Session, payload: TestEmailRequestDto) -> dict:
        persisted = self._repo.get_singleton(db)
        if payload.settings is not None:
            setting = EmailSetting()
            EmailSettingMapper.apply(setting, payload.settings)
            if not setting.password:
                setting.password = (persisted.password if persisted else None) or ""
        else:
            setting = self._ensure_singleton(db)
        self._assert_configured(setting)
        client = self._to_client(setting)
        subject = payload.subject or "AttendAI Test Email"
        message = payload.message or "This is a test email from AttendAI."
        client.send(payload.to_email, subject, message)
        return {"to_email": payload.to_email, "subject": subject}