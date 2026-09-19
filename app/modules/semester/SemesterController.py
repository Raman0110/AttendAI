import logging
from typing import List
from uuid import UUID

from fastapi import Depends
from app.shared.api_router import ApiRouter
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_current_active_user, get_current_admin_user
from app.modules.auth.User import User
from app.shared.api_response import ApiResponse
from app.shared.response_handler import ResponseHandler
from app.modules.semester.Dtos.SemesterRequestDto import SemesterCreateRequestDto, SemesterUpdateRequestDto
from app.modules.semester.Dtos.SemesterResponseDto import SemesterResponseDto
from app.modules.semester.SemesterService import SemesterService

logger = logging.getLogger(__name__)

router = ApiRouter(prefix="/api/semesters", tags=["Semesters"])
service = SemesterService()


@router.get("", response_model=ApiResponse[List[SemesterResponseDto]])
def get_all(
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    try:
        semesters = service.get_all(db)
        return ResponseHandler.success(data=semesters, message="Semesters retrieved successfully")
    except Exception as ex:
        logger.error(f"[get_all] Error: {ex}")
        return ResponseHandler.bad_request(message=str(ex))


@router.get("/active", response_model=ApiResponse[List[SemesterResponseDto]])
def get_active(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    try:
        semesters = service.get_active(db)
        return ResponseHandler.success(data=semesters, message="Active semesters retrieved successfully")
    except Exception as ex:
        logger.error(f"[get_active] Error: {ex}")
        return ResponseHandler.bad_request(message=str(ex))


@router.get("/{semester_id}", response_model=ApiResponse[SemesterResponseDto])
def get_by_id(
    semester_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    try:
        semester = service.get_by_id(db, semester_id)
        return ResponseHandler.success(data=semester, message="Semester retrieved successfully")
    except Exception as ex:
        logger.error(f"[get_by_id] Error: {ex}")
        return ResponseHandler.bad_request(message=str(ex))


@router.post("", response_model=ApiResponse[SemesterResponseDto])
def create(
    payload: SemesterCreateRequestDto,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_admin_user),
):
    try:
        semester = service.create(db, payload)
        return ResponseHandler.created(data=semester, message="Semester created successfully")
    except Exception as ex:
        logger.error(f"[create] Error: {ex}")
        return ResponseHandler.bad_request(message=str(ex))


@router.put("/{semester_id}", response_model=ApiResponse[SemesterResponseDto])
def update(
    semester_id: UUID,
    payload: SemesterUpdateRequestDto,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_admin_user),
):
    try:
        semester = service.update(db, semester_id, payload)
        return ResponseHandler.success(data=semester, message="Semester updated successfully")
    except Exception as ex:
        logger.error(f"[update] Error: {ex}")
        return ResponseHandler.bad_request(message=str(ex))


@router.delete("/{semester_id}", response_model=ApiResponse)
def delete(
    semester_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_admin_user),
):
    try:
        service.delete(db, semester_id)
        return ResponseHandler.deleted(message="Semester deleted successfully")
    except Exception as ex:
        logger.error(f"[delete] Error: {ex}")
        return ResponseHandler.bad_request(message=str(ex))
