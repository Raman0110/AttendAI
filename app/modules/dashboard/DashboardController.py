import logging

from fastapi import Depends
from app.shared.api_router import ApiRouter
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_current_active_user, require_role
from app.modules.auth.User import User
from app.shared.api_response import ApiResponse
from app.shared.response_handler import ResponseHandler
from app.modules.dashboard.DashboardService import DashboardService

logger = logging.getLogger(__name__)

router = ApiRouter(prefix="/api/dashboard", tags=["Dashboard"])
service = DashboardService()


@router.get("/summary", response_model=ApiResponse)
def get_summary(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    try:
        summary = service.get_summary(db)
        return ResponseHandler.success(data=summary, message="Dashboard summary retrieved successfully")
    except Exception as ex:
        logger.error(f"[get_summary] Error: {ex}")
        return ResponseHandler.bad_request(message=str(ex))


@router.get("/teacher-summary", response_model=ApiResponse)
def get_teacher_summary(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(["teacher"])),
):
    try:
        summary = service.get_teacher_summary(db, current_user.id)
        return ResponseHandler.success(data=summary, message="Teacher dashboard summary retrieved successfully")
    except Exception as ex:
        logger.error(f"[get_teacher_summary] Error: {ex}")
        return ResponseHandler.bad_request(message=str(ex))


@router.get("/student-summary", response_model=ApiResponse)
def get_student_summary(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(["student"])),
):
    try:
        summary = service.get_student_summary(db, current_user.id)
        return ResponseHandler.success(data=summary, message="Student dashboard summary retrieved successfully")
    except Exception as ex:
        logger.error(f"[get_student_summary] Error: {ex}")
        return ResponseHandler.bad_request(message=str(ex))
