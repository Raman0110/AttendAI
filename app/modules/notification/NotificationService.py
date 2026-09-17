import logging
from typing import List, Optional
from uuid import UUID

from sqlalchemy.orm import Session

from app.core.exceptions import NotFoundException
from app.core.unit_of_work import UnitOfWork
from app.modules.notification.Dtos.NotificationResponseDto import NotificationResponseDto
from app.modules.notification.Mappers.NotificationMapper import NotificationMapper
from app.modules.notification.Notification import Notification
from app.modules.notification.NotificationRepository import NotificationRepository

logger = logging.getLogger(__name__)


class NotificationService:

    def __init__(self):
        self._repo = NotificationRepository()

    # Internal create (not exposed as API, used by other services)
    def create_for_user(self, db: Session, user_id: UUID, title: str, body: Optional[str], type: str, link: Optional[str] = None) -> NotificationResponseDto:
        entity = Notification(
            user_id=user_id,
            title=title[:200],
            body=body[:1000] if body else None,
            type=type,
            link=link,
            is_read=False,
            is_active=True,
        )
        with UnitOfWork(db) as uow:
            self._repo.add(db, entity)
            uow.commit()
        # Pure WS: push via manager.sync_broadcast (thread-safe, works from sync threadpool, single worker)
        try:
            from app.modules.notification.NotificationWsManager import manager
            payload = NotificationMapper.to_response(entity).model_dump(mode="json")
            ok = manager.sync_broadcast(user_id, payload)
            if not ok:
                logger.debug(f"[notify] WS sync_broadcast returned false for {user_id}, will be visible after visibility fallback GET")
        except Exception as ex:
            logger.debug(f"[notify] WS manager not available: {ex}")
        return NotificationMapper.to_response(entity)

    def create_bulk(self, db: Session, user_ids: List[UUID], title: str, body: Optional[str], type: str, link: Optional[str] = None) -> int:
        count = 0
        for uid in set(user_ids):
            try:
                self.create_for_user(db, uid, title, body, type, link)
                count += 1
            except Exception as ex:
                logger.warning(f"[create_bulk] failed for {uid}: {ex}")
        return count

    def get_my(self, db: Session, user_id: UUID, unread_only: bool = False, limit: int = 20, skip: int = 0) -> List[NotificationResponseDto]:
        entities = self._repo.get_by_user(db, user_id, unread_only, limit, skip)
        return [NotificationMapper.to_response(e) for e in entities]

    def get_unread_count(self, db: Session, user_id: UUID) -> int:
        return self._repo.count_unread(db, user_id)

    def mark_read(self, db: Session, notification_id: UUID, user_id: UUID) -> NotificationResponseDto:
        entity = self._repo.get_by_id_for_user(db, notification_id, user_id)
        if not entity:
            raise NotFoundException(f"Notification {notification_id} not found")
        if not entity.is_read:
            with UnitOfWork(db) as uow:
                self._repo.mark_read(db, entity)
                uow.commit()
        return NotificationMapper.to_response(entity)

    def mark_all_read(self, db: Session, user_id: UUID) -> int:
        with UnitOfWork(db) as uow:
            count = self._repo.mark_all_read(db, user_id)
            uow.commit()
        return count
