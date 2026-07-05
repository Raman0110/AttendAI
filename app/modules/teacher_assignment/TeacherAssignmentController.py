import logging
from typing import List
from uuid import UUID

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_current_active_user
from app.modules.auth.User import User
from app.shared.api_response import ApiResponse
from app.shared.response_handler import ResponseHandler
from app.modules.teacher_assignment.Dtos.TeacherAssignmentRequestDto import TeacherAssignmentCreateRequestDto
from app.modules.teacher_assignment.Dtos.TeacherAssignmentResponseDto import TeacherAssignmentResponseDto
from app.modules.teacher_assignment.TeacherAssignmentService import TeacherAssignmentService

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/auth/users/{user_id}/teacher-assignments", tags=["Teacher Assignments"])
service = TeacherAssignmentService()


@router.get("", response_model=ApiResponse[List[TeacherAssignmentResponseDto]])
def get_teacher_assignments(
    user_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    try:
        assignments = service.get_by_teacher(db, user_id)
        return ResponseHandler.success(data=assignments, message="Teacher assignments retrieved successfully")
    except Exception as ex:
        logger.error(f"[get_teacher_assignments] Error: {ex}")
        return ResponseHandler.bad_request(message=str(ex))


@router.post("", response_model=ApiResponse[TeacherAssignmentResponseDto], status_code=status.HTTP_201_CREATED)
def assign_teacher(
    user_id: UUID,
    payload: TeacherAssignmentCreateRequestDto,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    try:
        payload.teacher_id = user_id
        assignment = service.assign(db, payload)
        return ResponseHandler.created(data=assignment, message="Teacher assigned successfully")
    except Exception as ex:
        logger.error(f"[assign_teacher] Error: {ex}")
        return ResponseHandler.bad_request(message=str(ex))


@router.post("/bulk", response_model=ApiResponse[List[TeacherAssignmentResponseDto]], status_code=status.HTTP_201_CREATED)
def bulk_assign_teacher(
    user_id: UUID,
    payload: list[dict],
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    try:
        pairs = [(UUID(item["program_id"]), UUID(item["semester_id"])) for item in payload]
        assignments = service.bulk_assign(db, user_id, pairs)
        return ResponseHandler.created(data=assignments, message="Teacher assigned to programs successfully")
    except Exception as ex:
        logger.error(f"[bulk_assign_teacher] Error: {ex}")
        return ResponseHandler.bad_request(message=str(ex))


@router.delete("/{assignment_id}", response_model=ApiResponse)
def unassign_teacher(
    user_id: UUID,
    assignment_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    try:
        service.unassign(db, assignment_id)
        return ResponseHandler.deleted(message="Teacher unassigned successfully")
    except Exception as ex:
        logger.error(f"[unassign_teacher] Error: {ex}")
        return ResponseHandler.bad_request(message=str(ex))


@router.delete("", response_model=ApiResponse)
def clear_teacher_assignments(
    user_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    try:
        service.clear_teacher_assignments(db, user_id)
        return ResponseHandler.deleted(message="All teacher assignments cleared successfully")
    except Exception as ex:
        logger.error(f"[clear_teacher_assignments] Error: {ex}")
        return ResponseHandler.bad_request(message=str(ex))
