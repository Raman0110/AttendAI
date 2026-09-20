import logging
from typing import List, Optional
from uuid import UUID
from datetime import date

from fastapi import Depends, Query, BackgroundTasks, Request
from app.shared.api_router import ApiRouter
from sqlalchemy.orm import Session
from app.modules.audit.AuditService import AuditService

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
from app.modules.attendance.Dtos.AttendanceSummaryDto import AttendanceSummaryResponseDto
from app.modules.attendance.AttendanceService import AttendanceService

logger = logging.getLogger(__name__)

router = ApiRouter(prefix="/api/attendance", tags=["Attendance"])
service = AttendanceService()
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


@router.get("/summary", response_model=ApiResponse[AttendanceSummaryResponseDto])
def get_summary(
    program_id: UUID = Query(...),
    semester_id: UUID = Query(...),
    subject_id: UUID = Query(...),
    start_date: date = Query(...),
    end_date: date = Query(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    try:
        summary = service.get_summary(db, program_id, semester_id, subject_id, start_date, end_date)
        return ResponseHandler.success(data=summary, message="Attendance summary retrieved successfully")
    except Exception as ex:
        logger.error(f"[get_summary] Error: {ex}")
        return ResponseHandler.bad_request(message=str(ex))


@router.get("/my", response_model=ApiResponse[List[AttendanceResponseDto]])
def get_my_attendance(
    start_date: Optional[date] = Query(None),
    end_date: Optional[date] = Query(None),
    subject_id: Optional[UUID] = Query(None),
    status: Optional[str] = Query(None, regex="^(present|late|absent)$"),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=200),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(["student"])),
):
    try:
        records = service.get_by_user_with_filters(db, current_user.id, start_date, end_date, subject_id, status, skip, limit)
        return ResponseHandler.success(data=records, message="My attendance retrieved successfully")
    except Exception as ex:
        logger.error(f"[get_my_attendance] Error: {ex}")
        return ResponseHandler.bad_request(message=str(ex))


@router.get("/user/{user_id}", response_model=ApiResponse[List[AttendanceResponseDto]])
def get_by_user(
    user_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    try:
        # Student can only view own
        if current_user.role == "student" and str(current_user.id) != str(user_id):
            return ResponseHandler.bad_request(message="Students can only view own attendance")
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
    subject_id: Optional[UUID] = Query(None, description="Filter by subject"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    try:
        if program_id or semester_id or subject_id:
            records = service.get_by_date_with_filters(db, date, program_id, semester_id, subject_id)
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


@router.post("/scan", response_model=ApiResponse[AttendanceResponseDto])
def scan_face(
    payload: FaceScanRequestDto,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(["teacher"])),
):
    try:
        record = service.scan_one(db, payload.encoding, payload.subject_id)
        return ResponseHandler.success(data=record, message="Face scanned successfully")
    except Exception as ex:
        logger.error(f"[scan_face] Error: {ex}")
        return ResponseHandler.bad_request(message=str(ex))


@router.post("/scan-batch", response_model=ApiResponse[FaceScanBatchResponseDto])
def scan_face_batch(
    request: Request,
    background_tasks: BackgroundTasks,
    payload: FaceScanBatchRequestDto,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(["teacher"])),
):
    try:
        service._validate_scan_context(db, current_user.id, payload.program_id, payload.semester_id, payload.subject_id)
        result = service.scan_batch(db, payload.encodings, payload.program_id, payload.semester_id, payload.subject_id, suppress_already_marked=payload.suppress_already_marked)
        _audit(request, background_tasks, current_user, "SCAN", "attendance", None, None, {"program_id": str(payload.program_id), "semester_id": str(payload.semester_id), "subject_id": str(payload.subject_id), "count": len(payload.encodings), "matched": sum(1 for r in result.results if r.status=="matched")})
        return ResponseHandler.success(data=result, message="Batch scan completed")
    except Exception as ex:
        logger.error(f"[scan_face_batch] Error: {ex}")
        return ResponseHandler.bad_request(message=str(ex))


@router.post("/scan-batch-from-images", response_model=ApiResponse[FaceScanBatchResponseDto])
def scan_face_batch_from_images(
    request: Request,
    background_tasks: BackgroundTasks,
    payload: FaceScanBatchFromImagesRequestDto,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(["teacher"])),
):
    try:
        result = service.scan_batch_from_images(
            db, payload.images, payload.program_id, payload.semester_id, payload.subject_id,
            current_user.id,
            suppress_already_marked=payload.suppress_already_marked,
        )
        _audit(request, background_tasks, current_user, "SCAN", "attendance", None, None, {"program_id": str(payload.program_id), "semester_id": str(payload.semester_id), "subject_id": str(payload.subject_id), "images": len(payload.images), "matched": sum(1 for r in result.results if r.status=="matched")})
        return ResponseHandler.success(data=result, message="Batch image scan completed")
    except Exception as ex:
        logger.error(f"[scan_face_batch_from_images] Error: {ex}")
        return ResponseHandler.bad_request(message=str(ex))


@router.get("/history/export", response_model=None)
def export_history(
    program_id: UUID = Query(...),
    semester_id: UUID = Query(...),
    subject_id: UUID = Query(...),
    start_date: date = Query(...),
    end_date: date = Query(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(["teacher"])),
):
    try:
        # Validate teacher is assigned to this exact program/semester/subject
        from app.modules.teacher_assignment.TeacherAssignmentRepository import TeacherAssignmentRepository
        assignment = TeacherAssignmentRepository().get_by_teacher_program_semester_subject(db, current_user.id, program_id, semester_id, subject_id)
        if assignment is None:
            return ResponseHandler.bad_request(message="You are not assigned to this subject for the selected program and semester")
        data = service.export_history_xlsx(db, program_id, semester_id, subject_id, start_date, end_date)
        from fastapi.responses import StreamingResponse
        import io
        headers = {"Content-Disposition": f"attachment; filename=AttendAI_Attendance_History_{start_date}_to_{end_date}.xlsx"}
        return StreamingResponse(io.BytesIO(data), media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", headers=headers)
    except Exception as ex:
        logger.error(f"[export_history] Error: {ex}")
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


@router.post("/mark", response_model=ApiResponse[AttendanceResponseDto])
def mark_attendance(
    request: Request,
    payload: AttendanceCreateRequestDto,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(["teacher"])),
):
    try:
        record = service.create(db, payload, marked_by=current_user.id)
        _audit(request, background_tasks, current_user, "CREATE", "attendance", getattr(record, 'id', None), None, {"user_id": str(payload.user_id), "subject_id": str(payload.subject_id), "date": str(payload.date), "status": payload.status})
        return ResponseHandler.created(data=record, message="Attendance marked successfully")
    except Exception as ex:
        logger.error(f"[mark_attendance] Error: {ex}")
        return ResponseHandler.bad_request(message=str(ex))


@router.post("", response_model=ApiResponse[AttendanceResponseDto])
def create(
    request: Request,
    payload: AttendanceCreateRequestDto,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    try:
        record = service.create(db, payload, marked_by=current_user.id)
        _audit(request, background_tasks, current_user, "CREATE", "attendance", getattr(record, 'id', None), None, {"user_id": str(payload.user_id), "subject_id": str(payload.subject_id), "date": str(payload.date), "status": payload.status})
        return ResponseHandler.created(data=record, message="Attendance record created successfully")
    except Exception as ex:
        logger.error(f"[create] Error: {ex}")
        return ResponseHandler.bad_request(message=str(ex))


@router.put("/{record_id}", response_model=ApiResponse[AttendanceResponseDto])
def update(
    record_id: UUID,
    payload: AttendanceUpdateRequestDto,
    request: Request,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    try:
        record = service.update(db, record_id, payload)
        _audit(request, background_tasks, current_user, "UPDATE", "attendance", record_id, {"record_id": str(record_id)}, payload.model_dump() if hasattr(payload, "model_dump") else str(payload))
        return ResponseHandler.success(data=record, message="Attendance record updated successfully")
    except Exception as ex:
        logger.error(f"[update] Error: {ex}")
        return ResponseHandler.bad_request(message=str(ex))


@router.delete("/{record_id}", response_model=ApiResponse)
def delete(
    record_id: UUID,
    request: Request,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    try:
        service.delete(db, record_id)
        _audit(request, background_tasks, current_user, "DELETE", "attendance", record_id, {"record_id": str(record_id)}, None)
        return ResponseHandler.deleted(message="Attendance record deleted successfully")
    except Exception as ex:
        logger.error(f"[delete] Error: {ex}")
        return ResponseHandler.bad_request(message=str(ex))