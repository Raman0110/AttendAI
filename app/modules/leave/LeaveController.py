import logging
from typing import List, Optional
from uuid import UUID
from fastapi import Depends
from app.shared.api_router import ApiRouter
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.dependencies import get_current_active_user, require_role
from app.modules.auth.User import User
from app.shared.api_response import ApiResponse
from app.shared.response_handler import ResponseHandler
from app.modules.leave.Dtos.LeaveRequestDto import LeaveCreateRequestDto, LeaveReviewRequestDto, LeaveResponseDto
from app.modules.leave.LeaveService import LeaveService

logger = logging.getLogger(__name__)
router = ApiRouter(prefix="/api/leave", tags=["Leave"])
service = LeaveService()

@router.post("", response_model=ApiResponse[List[LeaveResponseDto]])
def create_leave(
    payload: LeaveCreateRequestDto,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(["student"])),
):
    try:
        result = service.create(db, current_user, payload)
        return ResponseHandler.created(data=result, message="Leave request submitted")
    except Exception as ex:
        logger.error(f"[create_leave] {ex}")
        return ResponseHandler.bad_request(message=str(ex))

@router.get("/my", response_model=ApiResponse[List[LeaveResponseDto]])
def get_my(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(["student"])),
):
    try:
        data = service.get_my(db, current_user.id)
        return ResponseHandler.success(data=data, message="My leaves")
    except Exception as ex:
        logger.error(f"[get_my] {ex}")
        return ResponseHandler.bad_request(message=str(ex))

@router.get("/pending", response_model=ApiResponse[List[LeaveResponseDto]])
def get_pending(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(["teacher"])),
):
    try:
        data = service.get_pending_for_teacher(db, current_user.id)
        return ResponseHandler.success(data=data, message="Pending leaves")
    except Exception as ex:
        logger.error(f"[get_pending] {ex}")
        return ResponseHandler.bad_request(message=str(ex))

@router.get("/history", response_model=ApiResponse[List[LeaveResponseDto]])
def get_history(
    status: Optional[str] = None,
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(["teacher"])),
):
    try:
        data = service.get_history_for_teacher(db, current_user.id, status, skip, limit)
        return ResponseHandler.success(data=data, message="Leave history")
    except Exception as ex:
        logger.error(f"[get_history] {ex}")
        return ResponseHandler.bad_request(message=str(ex))

@router.put("/{leave_id}/review", response_model=ApiResponse[LeaveResponseDto])
def review(
    leave_id: UUID,
    payload: LeaveReviewRequestDto,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(["teacher"])),
):
    try:
        data = service.review(db, leave_id, current_user.id, payload)
        return ResponseHandler.success(data=data, message=f"Leave {payload.status}")
    except Exception as ex:
        logger.error(f"[review] {ex}")
        return ResponseHandler.bad_request(message=str(ex))
