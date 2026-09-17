from app.modules.notification.Notification import Notification
from app.modules.notification.Dtos.NotificationResponseDto import NotificationResponseDto


class NotificationMapper:

    @staticmethod
    def to_response(entity: Notification) -> NotificationResponseDto:
        return NotificationResponseDto(
            id=entity.id,
            user_id=entity.user_id,
            title=entity.title,
            body=entity.body,
            type=entity.type,
            link=entity.link,
            is_read=bool(entity.is_read),
            created_date=entity.created_date,
            modified_date=entity.modified_date,
        )
