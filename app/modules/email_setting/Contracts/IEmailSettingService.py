from abc import ABC, abstractmethod
from typing import Optional
from uuid import UUID

from sqlalchemy.orm import Session

from app.modules.email_setting.Dtos.EmailSettingRequestDto import EmailSettingUpdateRequestDto, TestEmailRequestDto
from app.modules.email_setting.Dtos.EmailSettingResponseDto import EmailSettingResponseDto


class IEmailSettingService(ABC):

    @abstractmethod
    def get(self, db: Session) -> EmailSettingResponseDto:
        pass

    @abstractmethod
    def save(self, db: Session, payload: EmailSettingUpdateRequestDto) -> EmailSettingResponseDto:
        pass

    @abstractmethod
    def send(self, db: Session, to_email: str, subject: str, body_text: str = "", body_html: Optional[str] = None) -> None:
        pass

    @abstractmethod
    def test(self, db: Session, payload: TestEmailRequestDto) -> dict:
        pass