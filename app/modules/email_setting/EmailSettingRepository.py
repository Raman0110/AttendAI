from typing import Optional

from sqlalchemy.orm import Session

from app.core.base_repository import BaseRepository
from app.modules.email_setting.Contracts.IEmailSettingRepository import IEmailSettingRepository
from app.modules.email_setting.EmailSetting import DEFAULT_EMAIL_SETTING_ID, EmailSetting


class EmailSettingRepository(BaseRepository[EmailSetting], IEmailSettingRepository):

    def __init__(self):
        super().__init__(EmailSetting)

    def get_singleton(self, db: Session) -> Optional[EmailSetting]:
        return db.query(EmailSetting).filter(EmailSetting.id == DEFAULT_EMAIL_SETTING_ID).first()

    def add(self, db: Session, entity: EmailSetting) -> EmailSetting:
        return super().add(db, entity)

    def update(self, db: Session, entity: EmailSetting) -> EmailSetting:
        return super().update(db, entity)