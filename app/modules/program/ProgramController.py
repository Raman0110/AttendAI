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
from app.modules.program.Dtos.ProgramRequestDto import ProgramCreateRequestDto, ProgramUpdateRequestDto
from app.modules.program.Dtos.ProgramResponseDto import ProgramResponseDto
from app.modules.program.ProgramService import ProgramService

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/programs", tags=["Programs"])
service = ProgramService()


@router.get("", response_model=ApiResponse[List[ProgramResponseDto]])
def get_all(
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    try:
        programs = service.get_all(db)
        return ResponseHandler.success(data=programs, message="Programs retrieved successfully")
    except Exception as ex:
        logger.error(f"[get_all] Error: {ex}")
        return ResponseHandler.bad_request(message=str(ex))


@router.get("/active", response_model=ApiResponse[List[ProgramResponseDto]])
def get_active(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    try:
        programs = service.get_active(db)
        return ResponseHandler.success(data=programs, message="Active programs retrieved successfully")
    except Exception as ex:
        logger.error(f"[get_active] Error: {ex}")
        return ResponseHandler.bad_request(message=str(ex))


@router.get("/{program_id}", response_model=ApiResponse[ProgramResponseDto])
def get_by_id(
    program_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    try:
        program = service.get_by_id(db, program_id)
        return ResponseHandler.success(data=program, message="Program retrieved successfully")
    except Exception as ex:
        logger.error(f"[get_by_id] Error: {ex}")
        return ResponseHandler.bad_request(message=str(ex))


@router.post("", response_model=ApiResponse[ProgramResponseDto], status_code=status.HTTP_201_CREATED)
def create(
    payload: ProgramCreateRequestDto,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    try:
        program = service.create(db, payload)
        return ResponseHandler.created(data=program, message="Program created successfully")
    except Exception as ex:
        logger.error(f"[create] Error: {ex}")
        return ResponseHandler.bad_request(message=str(ex))


@router.put("/{program_id}", response_model=ApiResponse[ProgramResponseDto])
def update(
    program_id: UUID,
    payload: ProgramUpdateRequestDto,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    try:
        program = service.update(db, program_id, payload)
        return ResponseHandler.success(data=program, message="Program updated successfully")
    except Exception as ex:
        logger.error(f"[update] Error: {ex}")
        return ResponseHandler.bad_request(message=str(ex))


@router.delete("/{program_id}", response_model=ApiResponse)
def delete(
    program_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    try:
        service.delete(db, program_id)
        return ResponseHandler.deleted(message="Program deleted successfully")
    except Exception as ex:
        logger.error(f"[delete] Error: {ex}")
        return ResponseHandler.bad_request(message=str(ex))
