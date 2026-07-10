import logging
from typing import List
from uuid import UUID
from datetime import date

from fastapi import Depends, Query
from app.shared.api_router import ApiRouter
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_current_active_user
from app.modules.auth.User import User
from app.shared.api_response import ApiResponse
from app.shared.response_handler import ResponseHandler
from app.modules.class_session.Dtos.ClassSessionRequestDto import ClassSessionCreateRequestDto
from app.modules.class_session.Dtos.ClassSessionResponseDto import ClassSessionResponseDto
from app.modules.class_session.ClassSessionService import ClassSessionService

logger = logging.getLogger(__name__)

router = ApiRouter(prefix="/api/class-sessions", tags=["Class Sessions"])
service = ClassSessionService()


@router.get("", response_model=ApiResponse[List[ClassSessionResponseDto]])
def get_sessions(
    program_id: UUID = Query(...),
    semester_id: UUID = Query(...),
    start_date: date = Query(...),
    end_date: date = Query(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    try:
        sessions = service.get_by_range(db, program_id, semester_id, start_date, end_date)
        return ResponseHandler.success(data=sessions, message="Class sessions retrieved successfully")
    except Exception as ex:
        logger.error(f"[get_sessions] Error: {ex}")
        return ResponseHandler.bad_request(message=str(ex))


@router.post("", response_model=ApiResponse[ClassSessionResponseDto])
def create_session(
    payload: ClassSessionCreateRequestDto,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    try:
        session = service.create(db, payload)
        return ResponseHandler.created(data=session, message="Class session created successfully")
    except Exception as ex:
        logger.error(f"[create_session] Error: {ex}")
        return ResponseHandler.bad_request(message=str(ex))


@router.delete("/{session_id}", response_model=ApiResponse)
def delete_session(
    session_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    try:
        service.delete(db, session_id)
        return ResponseHandler.deleted(message="Class session deleted successfully")
    except Exception as ex:
        logger.error(f"[delete_session] Error: {ex}")
        return ResponseHandler.bad_request(message=str(ex))