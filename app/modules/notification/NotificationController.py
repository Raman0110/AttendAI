import logging
from typing import List
from uuid import UUID

from fastapi import Depends, Query
from sqlalchemy.orm import Session

from app.shared.api_router import ApiRouter
from app.core.database import get_db
from app.core.dependencies import get_current_active_user
from app.modules.auth.User import User
from app.shared.api_response import ApiResponse
from app.shared.response_handler import ResponseHandler
from app.modules.notification.Dtos.NotificationResponseDto import NotificationResponseDto
from app.modules.notification.NotificationService import NotificationService

logger = logging.getLogger(__name__)
router = ApiRouter(prefix="/api/notifications", tags=["Notifications"])
service = NotificationService()


@router.get("/my", response_model=ApiResponse[List[NotificationResponseDto]])
def get_my(
    unread_only: bool = Query(False),
    limit: int = Query(20, ge=1, le=100),
    skip: int = Query(0, ge=0),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    try:
        data = service.get_my(db, current_user.id, unread_only, limit, skip)
        return ResponseHandler.success(data=data, message="Notifications retrieved")
    except Exception as ex:
        logger.error(f"[get_my] {ex}")
        return ResponseHandler.bad_request(message=str(ex))


@router.get("/unread-count", response_model=ApiResponse)
def get_unread_count(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    try:
        count = service.get_unread_count(db, current_user.id)
        return ResponseHandler.success(data={"count": count}, message="Unread count")
    except Exception as ex:
        logger.error(f"[unread-count] {ex}")
        return ResponseHandler.bad_request(message=str(ex))


@router.put("/{notification_id}/read", response_model=ApiResponse[NotificationResponseDto])
def mark_read(
    notification_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    try:
        data = service.mark_read(db, notification_id, current_user.id)
        return ResponseHandler.success(data=data, message="Marked as read")
    except Exception as ex:
        logger.error(f"[mark_read] {ex}")
        return ResponseHandler.bad_request(message=str(ex))


@router.post("/read-all", response_model=ApiResponse)
def mark_all_read(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    try:
        count = service.mark_all_read(db, current_user.id)
        return ResponseHandler.success(data={"updated": count}, message=f"{count} notifications marked as read")
    except Exception as ex:
        logger.error(f"[read-all] {ex}")
        return ResponseHandler.bad_request(message=str(ex))
