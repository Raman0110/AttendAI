from typing import List, Optional, cast
from uuid import UUID

from sqlalchemy.orm import Session

from app.core.base_repository import BaseRepository
from app.modules.email_template.Contracts.IEmailTemplateRepository import IEmailTemplateRepository
from app.modules.email_template.EmailTemplate import EmailTemplate


class EmailTemplateRepository(BaseRepository[EmailTemplate], IEmailTemplateRepository):

    def __init__(self):
        super().__init__(EmailTemplate)

    def get_by_id(self, db: Session, id: UUID) -> Optional[EmailTemplate]:
        return cast(Optional[EmailTemplate], super().get_by_id(db, id))

    def get_all(
        self,
        db: Session,
        skip: int = 0,
        limit: int = 100,
        template_type: Optional[str] = None,
    ) -> List[EmailTemplate]:
        query = db.query(EmailTemplate).filter(EmailTemplate.is_deleted == False)
        if template_type:
            query = query.filter(EmailTemplate.template_type == template_type)
        return query.order_by(EmailTemplate.created_at.asc()).offset(skip).limit(limit).all()

    def get_active_by_type(self, db: Session, template_type: str) -> Optional[EmailTemplate]:
        return (
            db.query(EmailTemplate)
            .filter(
                EmailTemplate.template_type == template_type,
                EmailTemplate.is_active == True,
                EmailTemplate.is_deleted == False,
            )
            .order_by(EmailTemplate.created_at.asc())
            .first()
        )

    def add(self, db: Session, entity: EmailTemplate) -> EmailTemplate:
        return super().add(db, entity)

    def update(self, db: Session, entity: EmailTemplate) -> EmailTemplate:
        return super().update(db, entity)

    def soft_delete(self, db: Session, entity: EmailTemplate) -> EmailTemplate:
        return super().soft_delete(db, entity)
