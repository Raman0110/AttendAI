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
from app.modules.program_semester_subject.Dtos.ProgramSemesterSubjectResponseDto import ProgramSemesterSubjectResponseDto
from app.modules.program_semester_subject.Dtos.ProgramSemesterSubjectRequestDto import BulkAssignSubjectsRequestDto
from app.modules.program_semester_subject.ProgramSemesterSubjectService import ProgramSemesterSubjectService

logger = logging.getLogger(__name__)

router = ApiRouter(prefix="/api/programs/{program_id}/semesters/{semester_id}/subjects", tags=["Program Semester Subjects"])
service = ProgramSemesterSubjectService()

program_router = ApiRouter(prefix="/api/programs/{program_id}/semester-subjects", tags=["Program Semester Subjects"])


@program_router.get("", response_model=ApiResponse[List[ProgramSemesterSubjectResponseDto]])
def get_program_subject_mappings(
    program_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    try:
        rows = service.get_by_program(db, program_id)
        return ResponseHandler.success(data=rows, message="Program subject mappings retrieved successfully")
    except Exception as ex:
        logger.error(f"[get_program_subject_mappings] Error: {ex}")
        return ResponseHandler.bad_request(message=str(ex))


@router.get("", response_model=ApiResponse[List[ProgramSemesterSubjectResponseDto]])
def get_mapped_subjects(
    program_id: UUID,
    semester_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    try:
        rows = service.get_by_program_semester(db, program_id, semester_id)
        return ResponseHandler.success(data=rows, message="Program semester subjects retrieved successfully")
    except Exception as ex:
        logger.error(f"[get_mapped_subjects] Error: {ex}")
        return ResponseHandler.bad_request(message=str(ex))


@router.post("", response_model=ApiResponse[List[ProgramSemesterSubjectResponseDto]])
def assign_subjects(
    program_id: UUID,
    semester_id: UUID,
    payload: BulkAssignSubjectsRequestDto,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_admin_user),
):
    try:
        rows = service.bulk_assign(db, program_id, semester_id, payload.subject_ids)
        return ResponseHandler.created(data=rows, message="Subjects assigned to program semester successfully")
    except Exception as ex:
        logger.error(f"[assign_subjects] Error: {ex}")
        return ResponseHandler.bad_request(message=str(ex))


@router.delete("/{mapping_id}", response_model=ApiResponse)
def unassign_subject(
    program_id: UUID,
    semester_id: UUID,
    mapping_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_admin_user),
):
    try:
        service.unassign(db, mapping_id)
        return ResponseHandler.deleted(message="Subject unassigned from program semester successfully")
    except Exception as ex:
        logger.error(f"[unassign_subject] Error: {ex}")
        return ResponseHandler.bad_request(message=str(ex))
