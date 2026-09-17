from typing import List, Optional
from uuid import UUID

from sqlalchemy.orm import Session

from app.core.base_repository import BaseRepository
from app.modules.notification.Notification import Notification


class NotificationRepository(BaseRepository[Notification]):

    def __init__(self):
        super().__init__(Notification)

    def get_by_user(self, db: Session, user_id: UUID, unread_only: bool = False, limit: int = 20, skip: int = 0) -> List[Notification]:
        q = db.query(Notification).filter(Notification.user_id == user_id, Notification.is_deleted == False)
        if unread_only:
            q = q.filter(Notification.is_read == False)
        q = q.order_by(Notification.created_date.desc()).offset(skip).limit(limit)
        return q.all()

    def count_unread(self, db: Session, user_id: UUID) -> int:
        return db.query(Notification).filter(Notification.user_id == user_id, Notification.is_deleted == False, Notification.is_read == False).count()

    def get_by_id_for_user(self, db: Session, notification_id: UUID, user_id: UUID) -> Optional[Notification]:
        return db.query(Notification).filter(Notification.id == notification_id, Notification.user_id == user_id, Notification.is_deleted == False).first()

    def mark_read(self, db: Session, entity: Notification) -> Notification:
        entity.is_read = True
        db.flush()
        return entity

    def mark_all_read(self, db: Session, user_id: UUID) -> int:
        count = db.query(Notification).filter(Notification.user_id == user_id, Notification.is_deleted == False, Notification.is_read == False).update({Notification.is_read: True}, synchronize_session=False)
        db.flush()
        return count
