import logging
from typing import List, Optional
from uuid import UUID
from datetime import date

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_current_active_user, require_role
from app.modules.auth.User import User
from app.shared.api_response import ApiResponse
from app.shared.response_handler import ResponseHandler
from app.modules.attendance.Dtos.AttendanceRequestDto import AttendanceCreateRequestDto, AttendanceUpdateRequestDto
from app.modules.attendance.Dtos.AttendanceResponseDto import AttendanceResponseDto
from app.modules.attendance.Dtos.FaceScanRequestDto import FaceScanRequestDto
from app.modules.attendance.Dtos.FaceScanBatchRequestDto import FaceScanBatchRequestDto
from app.modules.attendance.Dtos.FaceScanBatchFromImagesRequestDto import FaceScanBatchFromImagesRequestDto
from app.modules.attendance.Dtos.FaceScanBatchResponseDto import FaceScanBatchResponseDto
from app.modules.attendance.AttendanceService import AttendanceService

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/attendance", tags=["Attendance"])
service = AttendanceService()


@router.get("/user/{user_id}", response_model=ApiResponse[List[AttendanceResponseDto]])
def get_by_user(
    user_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    try:
        records = service.get_by_user(db, user_id)
        return ResponseHandler.success(data=records, message="Attendance records retrieved successfully")
    except Exception as ex:
        logger.error(f"[get_by_user] Error: {ex}")
        return ResponseHandler.bad_request(message=str(ex))


@router.get("/date", response_model=ApiResponse[List[AttendanceResponseDto]])
def get_by_date(
    date: date = Query(..., description="Date in YYYY-MM-DD format"),
    program_id: Optional[UUID] = Query(None, description="Filter by program"),
    semester_id: Optional[UUID] = Query(None, description="Filter by semester"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    try:
        if program_id or semester_id:
            records = service.get_by_date_with_filters(db, date, program_id, semester_id)
        else:
            records = service.get_by_date(db, date)
        return ResponseHandler.success(data=records, message=f"Attendance records for {date} retrieved successfully")
    except Exception as ex:
        logger.error(f"[get_by_date] Error: {ex}")
        return ResponseHandler.bad_request(message=str(ex))


@router.get("/range", response_model=ApiResponse[List[AttendanceResponseDto]])
def get_by_date_range(
    start_date: date = Query(..., description="Start date in YYYY-MM-DD format"),
    end_date: date = Query(..., description="End date in YYYY-MM-DD format"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    try:
        records = service.get_by_date_range(db, start_date, end_date)
        return ResponseHandler.success(
            data=records,
            message=f"Attendance records from {start_date} to {end_date} retrieved successfully",
        )
    except Exception as ex:
        logger.error(f"[get_by_date_range] Error: {ex}")
        return ResponseHandler.bad_request(message=str(ex))


@router.get("/export", response_model=ApiResponse[List[AttendanceResponseDto]])
def export(
    start_date: date = Query(None, description="Start date in YYYY-MM-DD format"),
    end_date: date = Query(None, description="End date in YYYY-MM-DD format"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    try:
        if start_date and end_date:
            records = service.get_by_date_range(db, start_date, end_date)
        else:
            records = service.get_by_date(db, date.today())
        return ResponseHandler.success(data=records, message="Attendance exported successfully")
    except Exception as ex:
        logger.error(f"[export] Error: {ex}")
        return ResponseHandler.bad_request(message=str(ex))


@router.post("/scan", response_model=ApiResponse[AttendanceResponseDto], status_code=status.HTTP_200_OK)
def scan_face(
    payload: FaceScanRequestDto,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(["teacher"])),
):
    try:
        record = service.scan_one(db, payload.encoding)
        return ResponseHandler.success(data=record, message="Face scanned successfully")
    except Exception as ex:
        logger.error(f"[scan_face] Error: {ex}")
        return ResponseHandler.bad_request(message=str(ex))


@router.post("/scan-batch", response_model=ApiResponse[FaceScanBatchResponseDto], status_code=status.HTTP_200_OK)
def scan_face_batch(
    payload: FaceScanBatchRequestDto,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(["teacher"])),
):
    try:
        result = service.scan_batch(db, payload.encodings)
        return ResponseHandler.success(data=result, message="Batch scan completed")
    except Exception as ex:
        logger.error(f"[scan_face_batch] Error: {ex}")
        return ResponseHandler.bad_request(message=str(ex))


@router.post("/scan-batch-from-images", response_model=ApiResponse[FaceScanBatchResponseDto], status_code=status.HTTP_200_OK)
def scan_face_batch_from_images(
    payload: FaceScanBatchFromImagesRequestDto,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(["teacher"])),
):
    try:
        result = service.scan_batch_from_images(db, payload.images)
        return ResponseHandler.success(data=result, message="Batch image scan completed")
    except Exception as ex:
        logger.error(f"[scan_face_batch_from_images] Error: {ex}")
        return ResponseHandler.bad_request(message=str(ex))


@router.get("/{record_id}", response_model=ApiResponse[AttendanceResponseDto])
def get_by_id(
    record_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    try:
        record = service.get_by_id(db, record_id)
        return ResponseHandler.success(data=record, message="Attendance record retrieved successfully")
    except Exception as ex:
        logger.error(f"[get_by_id] Error: {ex}")
        return ResponseHandler.bad_request(message=str(ex))


@router.post("/mark", response_model=ApiResponse[AttendanceResponseDto], status_code=status.HTTP_201_CREATED)
def mark_attendance(
    payload: AttendanceCreateRequestDto,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(["teacher"])),
):
    try:
        record = service.create(db, payload)
        return ResponseHandler.created(data=record, message="Attendance marked successfully")
    except Exception as ex:
        logger.error(f"[mark_attendance] Error: {ex}")
        return ResponseHandler.bad_request(message=str(ex))


@router.post("", response_model=ApiResponse[AttendanceResponseDto], status_code=status.HTTP_201_CREATED)
def create(
    payload: AttendanceCreateRequestDto,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    try:
        record = service.create(db, payload)
        return ResponseHandler.created(data=record, message="Attendance record created successfully")
    except Exception as ex:
        logger.error(f"[create] Error: {ex}")
        return ResponseHandler.bad_request(message=str(ex))


@router.put("/{record_id}", response_model=ApiResponse[AttendanceResponseDto])
def update(
    record_id: UUID,
    payload: AttendanceUpdateRequestDto,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    try:
        record = service.update(db, record_id, payload)
        return ResponseHandler.success(data=record, message="Attendance record updated successfully")
    except Exception as ex:
        logger.error(f"[update] Error: {ex}")
        return ResponseHandler.bad_request(message=str(ex))


@router.delete("/{record_id}", response_model=ApiResponse)
def delete(
    record_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    try:
        service.delete(db, record_id)
        return ResponseHandler.deleted(message="Attendance record deleted successfully")
    except Exception as ex:
        logger.error(f"[delete] Error: {ex}")
        return ResponseHandler.bad_request(message=str(ex))
