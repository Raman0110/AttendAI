from abc import ABC, abstractmethod
from typing import Optional

from sqlalchemy.orm import Session

from app.modules.email_setting.EmailSetting import EmailSetting


class IEmailSettingRepository(ABC):

    @abstractmethod
    def get_singleton(self, db: Session) -> Optional[EmailSetting]:
        pass

    @abstractmethod
    def add(self, db: Session, entity: EmailSetting) -> EmailSetting:
        pass

    @abstractmethod
    def update(self, db: Session, entity: EmailSetting) -> EmailSetting:
        pass