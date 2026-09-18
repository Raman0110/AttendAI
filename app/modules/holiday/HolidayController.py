import logging
from typing import List, Optional
from uuid import UUID
from datetime import date

from fastapi import Depends, Query, BackgroundTasks, Request
from sqlalchemy.orm import Session

from app.shared.api_router import ApiRouter
from app.core.database import get_db
from app.core.dependencies import get_current_active_user, require_role
from app.modules.auth.User import User
from app.shared.api_response import ApiResponse
from app.shared.response_handler import ResponseHandler
from app.modules.holiday.Dtos.HolidayRequestDto import HolidayCreateRequestDto, HolidayUpdateRequestDto
from app.modules.holiday.Dtos.HolidayResponseDto import HolidayResponseDto
from app.modules.holiday.HolidayService import HolidayService
from app.modules.audit.AuditService import AuditService

logger = logging.getLogger(__name__)
router = ApiRouter(prefix="/api/holidays", tags=["Holidays"])
service = HolidayService()
audit_service = AuditService()

def _audit(request: Request, background_tasks: BackgroundTasks, actor: User, action: str, entity_type: str, entity_id, before, after):
    try:
        ip = request.client.host if request.client else None
        ua = request.headers.get("user-agent") if request.headers else None
        actor_id = getattr(actor, "id", None)
        actor_name = getattr(actor, "full_name", None) or getattr(actor, "username", None) or (str(actor_id)[:8] if actor_id else None)
        background_tasks.add_task(audit_service.log_async, actor_id, actor_name, action, entity_type, entity_id, before, after, ip, ua)
    except Exception:
        pass


@router.get("", response_model=ApiResponse[List[HolidayResponseDto]])
def get_all(
    program_id: Optional[UUID] = Query(None),
    start_date: Optional[date] = Query(None),
    end_date: Optional[date] = Query(None),
    year: Optional[int] = Query(None, ge=2000, le=2100),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=200),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    try:
        if year and not start_date and not end_date:
            start_date = date(year, 1, 1)
            end_date = date(year, 12, 31)
        data = service.get_all(db, program_id, start_date, end_date, skip, limit)
        return ResponseHandler.success(data=data, message="Holidays retrieved successfully")
    except Exception as ex:
        logger.error(f"[get_all_holidays] Error: {ex}")
        return ResponseHandler.bad_request(message=str(ex))


@router.get("/calendar", response_model=ApiResponse)
def get_calendar(
    year: int = Query(..., ge=2000, le=2100),
    program_id: Optional[UUID] = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    try:
        data = service.get_calendar(db, year, program_id)
        return ResponseHandler.success(data=data, message="Holiday calendar retrieved successfully")
    except Exception as ex:
        logger.error(f"[get_calendar] Error: {ex}")
        return ResponseHandler.bad_request(message=str(ex))


@router.get("/{holiday_id}", response_model=ApiResponse[HolidayResponseDto])
def get_by_id(
    holiday_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    try:
        data = service.get_by_id(db, holiday_id)
        return ResponseHandler.success(data=data, message="Holiday retrieved successfully")
    except Exception as ex:
        logger.error(f"[get_by_id] Error: {ex}")
        return ResponseHandler.bad_request(message=str(ex))


@router.post("", response_model=ApiResponse[HolidayResponseDto])
def create(
    request: Request,
    background_tasks: BackgroundTasks,
    payload: HolidayCreateRequestDto,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(["admin"])),
):
    try:
        data = service.create(db, payload)
        _audit(request, background_tasks, current_user, "CREATE", "holiday", getattr(data, 'id', None), None, payload.model_dump(mode="json") if hasattr(payload, "model_dump") else str(payload))
        return ResponseHandler.created(data=data, message="Holiday created successfully")
    except Exception as ex:
        logger.error(f"[create_holiday] Error: {ex}")
        return ResponseHandler.bad_request(message=str(ex))


@router.put("/{holiday_id}", response_model=ApiResponse[HolidayResponseDto])
def update(
    holiday_id: UUID,
    request: Request,
    background_tasks: BackgroundTasks,
    payload: HolidayUpdateRequestDto,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(["admin"])),
):
    try:
        data = service.update(db, holiday_id, payload)
        _audit(request, background_tasks, current_user, "UPDATE", "holiday", holiday_id, {"holiday_id": str(holiday_id)}, payload.model_dump(mode="json") if hasattr(payload, "model_dump") else str(payload))
        return ResponseHandler.success(data=data, message="Holiday updated successfully")
    except Exception as ex:
        logger.error(f"[update_holiday] Error: {ex}")
        return ResponseHandler.bad_request(message=str(ex))


@router.delete("/{holiday_id}", response_model=ApiResponse)
def delete(
    holiday_id: UUID,
    request: Request,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(["admin"])),
):

    try:
        service.delete(db, holiday_id)
        _audit(request, background_tasks, current_user, "DELETE", "holiday", holiday_id, {"holiday_id": str(holiday_id)}, None)
        return ResponseHandler.deleted(message="Holiday deleted successfully")
    except Exception as ex:
        logger.error(f"[delete_holiday] Error: {ex}")
        return ResponseHandler.bad_request(message=str(ex))
