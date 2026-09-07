from abc import ABC, abstractmethod
from typing import List, Optional
from uuid import UUID

from sqlalchemy.orm import Session

from app.modules.email_template.Dtos.EmailTemplateRequestDto import (
    EmailTemplateCreateRequestDto,
    EmailTemplateUpdateRequestDto,
    SendEmailRequestDto,
)
from app.modules.email_template.Dtos.EmailTemplateResponseDto import (
    EmailTemplateResponseDto,
    SendEmailResultDto,
)


class IEmailTemplateService(ABC):

    @abstractmethod
    def get_all(self, db: Session, template_type: Optional[str] = None) -> List[EmailTemplateResponseDto]:
        pass

    @abstractmethod
    def get_by_id(self, db: Session, template_id: UUID) -> EmailTemplateResponseDto:
        pass

    @abstractmethod
    def create(self, db: Session, payload: EmailTemplateCreateRequestDto) -> EmailTemplateResponseDto:
        pass

    @abstractmethod
    def update(self, db: Session, template_id: UUID, payload: EmailTemplateUpdateRequestDto) -> EmailTemplateResponseDto:
        pass

    @abstractmethod
    def delete(self, db: Session, template_id: UUID) -> None:
        pass

    @abstractmethod
    def send_typed(
        self, db: Session, template_type: str, to_email: str,
        context: dict, fallback_subject: str, fallback_body: str,
    ) -> None:
        pass

    @abstractmethod
    def send(self, db: Session, payload: SendEmailRequestDto) -> SendEmailResultDto:
        pass