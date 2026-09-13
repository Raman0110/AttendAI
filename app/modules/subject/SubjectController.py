import logging
from typing import List, Optional
from uuid import UUID

from fastapi import Depends, Query
from app.shared.api_router import ApiRouter
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_current_active_user, require_role
from app.modules.auth.User import User
from app.shared.api_response import ApiResponse
from app.shared.response_handler import ResponseHandler
from app.modules.subject.Dtos.SubjectRequestDto import SubjectCreateRequestDto, SubjectUpdateRequestDto
from app.modules.subject.Dtos.SubjectResponseDto import SubjectResponseDto
from app.modules.subject.SubjectService import SubjectService

logger = logging.getLogger(__name__)

router = ApiRouter(prefix="/api/subjects", tags=["Subjects"])
service = SubjectService()


@router.get("", response_model=ApiResponse[List[SubjectResponseDto]])
def get_all(
    skip: int = Query(0, ge=0),
    limit: int = Query(10, ge=1, le=100),
    search: Optional[str] = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    try:
        subjects = service.get_all(db, skip=skip, limit=limit, search=search)
        return ResponseHandler.success(data=subjects, message="Subjects retrieved successfully")
    except Exception as ex:
        logger.error(f"[get_all_subjects] Error: {ex}")
        return ResponseHandler.bad_request(message=str(ex))


@router.get("/count", response_model=ApiResponse[int])
def count_subjects(
    search: Optional[str] = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    try:
        total = service._repo.count(db, search=search)
        return ResponseHandler.success(data=total, message="Subjects count retrieved successfully")
    except Exception as ex:
        logger.error(f"[count_subjects] Error: {ex}")
        return ResponseHandler.bad_request(message=str(ex))


@router.get("/{subject_id}", response_model=ApiResponse[SubjectResponseDto])
def get_by_id(
    subject_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    try:
        subject = service.get_by_id(db, subject_id)
        return ResponseHandler.success(data=subject, message="Subject retrieved successfully")
    except Exception as ex:
        logger.error(f"[get_by_id_subject] Error: {ex}")
        return ResponseHandler.bad_request(message=str(ex))


@router.post("", response_model=ApiResponse[SubjectResponseDto])
def create(
    payload: SubjectCreateRequestDto,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(["admin"])),
):
    try:
        subject = service.create(db, payload)
        return ResponseHandler.created(data=subject, message="Subject created successfully")
    except Exception as ex:
        logger.error(f"[create_subject] Error: {ex}")
        return ResponseHandler.bad_request(message=str(ex))


@router.put("/{subject_id}", response_model=ApiResponse[SubjectResponseDto])
def update(
    subject_id: UUID,
    payload: SubjectUpdateRequestDto,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(["admin"])),
):
    try:
        subject = service.update(db, subject_id, payload)
        return ResponseHandler.success(data=subject, message="Subject updated successfully")
    except Exception as ex:
        logger.error(f"[update_subject] Error: {ex}")
        return ResponseHandler.bad_request(message=str(ex))


@router.delete("/{subject_id}", response_model=ApiResponse)
def delete(
    subject_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(["admin"])),
):
    try:
        service.delete(db, subject_id)
        return ResponseHandler.deleted(message="Subject deleted successfully")
    except Exception as ex:
        logger.error(f"[delete_subject] Error: {ex}")
        return ResponseHandler.bad_request(message=str(ex))
