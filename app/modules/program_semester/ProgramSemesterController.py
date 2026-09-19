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
from app.modules.program_semester.Dtos.ProgramSemesterResponseDto import ProgramSemesterResponseDto
from app.modules.program_semester.Dtos.ProgramSemesterRequestDto import BulkAssignSemestersRequestDto
from app.modules.program_semester.ProgramSemesterService import ProgramSemesterService

logger = logging.getLogger(__name__)

router = ApiRouter(prefix="/api/programs/{program_id}/semesters", tags=["Program Semesters"])
service = ProgramSemesterService()


@router.get("", response_model=ApiResponse[List[ProgramSemesterResponseDto]])
def get_program_semesters(
    program_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    try:
        assignments = service.get_by_program(db, program_id)
        return ResponseHandler.success(data=assignments, message="Program semesters retrieved successfully")
    except Exception as ex:
        logger.error(f"[get_program_semesters] Error: {ex}")
        return ResponseHandler.bad_request(message=str(ex))


@router.post("", response_model=ApiResponse[List[ProgramSemesterResponseDto]])
def assign_semesters(
    program_id: UUID,
    payload: BulkAssignSemestersRequestDto,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_admin_user),
):
    try:
        assignments = service.bulk_assign(db, program_id, payload.semester_ids)
        return ResponseHandler.created(data=assignments, message="Semesters assigned to program successfully")
    except Exception as ex:
        logger.error(f"[assign_semesters] Error: {ex}")
        return ResponseHandler.bad_request(message=str(ex))


@router.delete("/{assignment_id}", response_model=ApiResponse)
def unassign_semester(
    program_id: UUID,
    assignment_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_admin_user),
):
    try:
        service.unassign(db, assignment_id)
        return ResponseHandler.deleted(message="Semester unassigned from program successfully")
    except Exception as ex:
        logger.error(f"[unassign_semester] Error: {ex}")
        return ResponseHandler.bad_request(message=str(ex))