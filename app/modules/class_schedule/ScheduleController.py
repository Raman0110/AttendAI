import logging
from typing import List, Optional
from uuid import UUID

from fastapi import Depends, Query
from app.shared.api_router import ApiRouter
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_current_active_user, get_current_admin_user
from app.modules.auth.User import User
from app.shared.api_response import ApiResponse
from app.shared.response_handler import ResponseHandler
from app.modules.class_schedule.Dtos.ScheduleSlotRequestDto import ScheduleSlotCreateRequestDto, ScheduleSlotUpdateRequestDto
from app.modules.class_schedule.Dtos.ScheduleSlotResponseDto import ScheduleSlotResponseDto
from app.modules.class_schedule.ScheduleService import ScheduleService

logger = logging.getLogger(__name__)

router = ApiRouter(prefix="/api/schedule", tags=["Schedule"])
service = ScheduleService()


@router.get("", response_model=ApiResponse[List[ScheduleSlotResponseDto]])
def get_schedule(
    program_id: UUID = Query(...),
    semester_id: UUID = Query(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    try:
        rows = service.get_by_program_semester(db, program_id, semester_id)
        return ResponseHandler.success(data=rows, message="Schedule retrieved successfully")
    except Exception as ex:
        logger.error(f"[get_schedule] Error: {ex}")
        return ResponseHandler.bad_request(message=str(ex))


@router.get("/my", response_model=ApiResponse[List[ScheduleSlotResponseDto]])
def get_my_schedule(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    try:
        rows = service.get_my(db, current_user.id, current_user.role, current_user.program_id, current_user.semester_id)
        return ResponseHandler.success(data=rows, message="My schedule retrieved successfully")
    except Exception as ex:
        logger.error(f"[get_my_schedule] Error: {ex}")
        return ResponseHandler.bad_request(message=str(ex))


@router.post("", response_model=ApiResponse[ScheduleSlotResponseDto])
def create_slot(
    payload: ScheduleSlotCreateRequestDto,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_admin_user),
):
    try:
        row = service.create(db, payload)
        return ResponseHandler.created(data=row, message="Schedule slot created successfully")
    except Exception as ex:
        logger.error(f"[create_slot] Error: {ex}")
        return ResponseHandler.bad_request(message=str(ex))


@router.put("/{slot_id}", response_model=ApiResponse[ScheduleSlotResponseDto])
def update_slot(
    slot_id: UUID,
    payload: ScheduleSlotUpdateRequestDto,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_admin_user),
):
    try:
        row = service.update(db, slot_id, payload)
        return ResponseHandler.success(data=row, message="Schedule slot updated successfully")
    except Exception as ex:
        logger.error(f"[update_slot] Error: {ex}")
        return ResponseHandler.bad_request(message=str(ex))


@router.delete("/{slot_id}", response_model=ApiResponse)
def delete_slot(
    slot_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_admin_user),
):
    try:
        service.delete(db, slot_id)
        return ResponseHandler.deleted(message="Schedule slot deleted successfully")
    except Exception as ex:
        logger.error(f"[delete_slot] Error: {ex}")
        return ResponseHandler.bad_request(message=str(ex))
