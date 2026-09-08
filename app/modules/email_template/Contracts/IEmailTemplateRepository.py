from abc import ABC, abstractmethod
from typing import List, Optional
from uuid import UUID

from sqlalchemy.orm import Session

from app.modules.email_template.EmailTemplate import EmailTemplate


class IEmailTemplateRepository(ABC):

    @abstractmethod
    def get_by_id(self, db: Session, id: UUID) -> Optional[EmailTemplate]:
        pass

    @abstractmethod
    def get_all(
        self,
        db: Session,
        skip: int = 0,
        limit: int = 100,
        template_type: Optional[str] = None,
    ) -> List[EmailTemplate]:
        pass

    @abstractmethod
    def get_active_by_type(self, db: Session, template_type: str) -> Optional[EmailTemplate]:
        pass

    @abstractmethod
    def add(self, db: Session, entity: EmailTemplate) -> EmailTemplate:
        pass

    @abstractmethod
    def update(self, db: Session, entity: EmailTemplate) -> EmailTemplate:
        pass

    @abstractmethod
    def soft_delete(self, db: Session, entity: EmailTemplate) -> EmailTemplate:
        pass
