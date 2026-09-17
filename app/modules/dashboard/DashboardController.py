import logging
from datetime import date
from typing import Optional
from uuid import UUID

from fastapi import Depends, Query
from app.shared.api_router import ApiRouter
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_current_active_user, require_role
from app.modules.auth.User import User
from app.shared.api_response import ApiResponse
from app.shared.response_handler import ResponseHandler
from app.modules.dashboard.DashboardService import DashboardService

logger = logging.getLogger(__name__)

router = ApiRouter(prefix="/api/dashboard", tags=["Dashboard"])
service = DashboardService()


@router.get("/summary", response_model=ApiResponse)
def get_summary(
    program_id: Optional[UUID] = Query(None),
    semester_id: Optional[UUID] = Query(None),
    subject_id: Optional[UUID] = Query(None),
    start_date: Optional[date] = Query(None),
    end_date: Optional[date] = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(["teacher", "supervisor", "coordinator"])),
):
    try:
        summary = service.get_summary(db, program_id, semester_id, subject_id, start_date, end_date)
        return ResponseHandler.success(data=summary, message="Dashboard summary retrieved successfully")
    except Exception as ex:
        logger.error(f"[get_summary] Error: {ex}")
        return ResponseHandler.bad_request(message=str(ex))


@router.get("/admin-overview", response_model=ApiResponse)
def get_admin_overview(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(["admin"])),
):
    try:
        data = service.get_admin_overview(db)
        return ResponseHandler.success(data=data, message="Admin overview retrieved successfully")
    except Exception as ex:
        logger.error(f"[get_admin_overview] Error: {ex}")
        return ResponseHandler.bad_request(message=str(ex))


@router.get("/teacher-summary", response_model=ApiResponse)
def get_teacher_summary(
    program_id: Optional[UUID] = Query(None),
    semester_id: Optional[UUID] = Query(None),
    subject_id: Optional[UUID] = Query(None),
    start_date: Optional[date] = Query(None),
    end_date: Optional[date] = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(["teacher"])),
):
    try:
        summary = service.get_teacher_summary(db, current_user.id, program_id, semester_id, subject_id, start_date, end_date)
        return ResponseHandler.success(data=summary, message="Teacher dashboard summary retrieved successfully")
    except Exception as ex:
        logger.error(f"[get_teacher_summary] Error: {ex}")
        return ResponseHandler.bad_request(message=str(ex))


@router.get("/student-summary", response_model=ApiResponse)
def get_student_summary(
    start_date: Optional[date] = Query(None),
    end_date: Optional[date] = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(["student"])),
):
    try:
        summary = service.get_student_summary(db, current_user.id, start_date, end_date)
        return ResponseHandler.success(data=summary, message="Student dashboard summary retrieved successfully")
    except Exception as ex:
        logger.error(f"[get_student_summary] Error: {ex}")
        return ResponseHandler.bad_request(message=str(ex))


@router.get("/trends", response_model=ApiResponse)
def get_trends(
    program_id: Optional[UUID] = Query(None),
    semester_id: Optional[UUID] = Query(None),
    subject_id: Optional[UUID] = Query(None),
    start_date: Optional[date] = Query(None),
    end_date: Optional[date] = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(["teacher", "supervisor", "coordinator"])),
):
    try:
        # Teacher sees only assigned scope, supervisor sees all
        teacher_id = current_user.id if current_user.role == "teacher" else None
        data = service.get_trends(db, program_id, semester_id, subject_id, start_date, end_date, teacher_id)
        return ResponseHandler.success(data=data, message="Trends retrieved successfully")
    except Exception as ex:
        logger.error(f"[get_trends] Error: {ex}")
        return ResponseHandler.bad_request(message=str(ex))


@router.get("/subjects", response_model=ApiResponse)
def get_subject_breakdown(
    program_id: Optional[UUID] = Query(None),
    semester_id: Optional[UUID] = Query(None),
    start_date: Optional[date] = Query(None),
    end_date: Optional[date] = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(["teacher", "supervisor", "coordinator"])),
):
    try:
        teacher_id = current_user.id if current_user.role == "teacher" else None
        data = service.get_subject_breakdown(db, program_id, semester_id, start_date, end_date, teacher_id)
        return ResponseHandler.success(data=data, message="Subject breakdown retrieved successfully")
    except Exception as ex:
        logger.error(f"[get_subject_breakdown] Error: {ex}")
        return ResponseHandler.bad_request(message=str(ex))


@router.get("/students/ranking", response_model=ApiResponse)
def get_student_ranking(
    program_id: Optional[UUID] = Query(None),
    semester_id: Optional[UUID] = Query(None),
    subject_id: Optional[UUID] = Query(None),
    start_date: Optional[date] = Query(None),
    end_date: Optional[date] = Query(None),
    limit: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(["teacher", "supervisor", "coordinator"])),
):
    try:
        teacher_id = current_user.id if current_user.role == "teacher" else None
        data = service.get_student_ranking(db, program_id, semester_id, subject_id, start_date, end_date, teacher_id, limit)
        return ResponseHandler.success(data=data, message="Student ranking retrieved successfully")
    except Exception as ex:
        logger.error(f"[get_student_ranking] Error: {ex}")
        return ResponseHandler.bad_request(message=str(ex))


@router.post("/ml/train", response_model=ApiResponse)
@router.get("/ml/train", response_model=ApiResponse)
def train_ml(
    program_id: Optional[UUID] = Query(None),
    semester_id: Optional[UUID] = Query(None),
    subject_id: Optional[UUID] = Query(None),
    start_date: Optional[date] = Query(None),
    end_date: Optional[date] = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(["teacher", "supervisor", "coordinator"])),
):
    try:
        result = service.train_at_risk_model(db, program_id, semester_id, subject_id, start_date, end_date)
        return ResponseHandler.success(data=result, message="Predictions updated")
    except Exception as ex:
        logger.error(f"[train_ml] Error: {ex}")
        return ResponseHandler.bad_request(message=str(ex))


@router.get("/ml/at-risk", response_model=ApiResponse)
def predict_ml(
    program_id: Optional[UUID] = Query(None),
    semester_id: Optional[UUID] = Query(None),
    subject_id: Optional[UUID] = Query(None),
    start_date: Optional[date] = Query(None),
    end_date: Optional[date] = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(["teacher", "supervisor", "coordinator"])),
):
    try:
        teacher_id = current_user.id if current_user.role == "teacher" else None
        data = service.predict_at_risk(db, program_id, semester_id, subject_id, start_date, end_date, teacher_id)
        return ResponseHandler.success(data=data, message="High risk predictions")
    except Exception as ex:
        logger.error(f"[predict_ml] Error: {ex}")
        return ResponseHandler.bad_request(message=str(ex))


@router.get("/export", response_model=None)
def export_dashboard(
    program_id: Optional[UUID] = Query(None),
    semester_id: Optional[UUID] = Query(None),
    subject_id: Optional[UUID] = Query(None),
    start_date: Optional[date] = Query(None),
    end_date: Optional[date] = Query(None),
    format: str = Query("csv", regex="^(csv|json|xlsx|pdf)$"),
    limit: int = Query(100, ge=1, le=500),
    include_charts: bool = Query(True),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(["teacher", "supervisor", "coordinator"])),
):
    try:
        teacher_id = current_user.id if current_user.role == "teacher" else None
        if format in ("xlsx", "pdf"):
            from fastapi.responses import StreamingResponse
            import io
            if format == "xlsx":
                data = service.export_xlsx(db, program_id, semester_id, subject_id, start_date, end_date, teacher_id, limit, include_charts)
                headers = {"Content-Disposition": f"attachment; filename=AttendAI_Dashboard_{date.today().isoformat()}.xlsx"}
                return StreamingResponse(io.BytesIO(data), media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", headers=headers)
            else:
                data = service.export_pdf(db, program_id, semester_id, subject_id, start_date, end_date, teacher_id, limit, include_charts)
                headers = {"Content-Disposition": f"attachment; filename=AttendAI_Dashboard_{date.today().isoformat()}.pdf"}
                return StreamingResponse(io.BytesIO(data), media_type="application/pdf", headers=headers)
        # legacy csv/json (kept for compatibility)
        trends = service.get_trends(db, program_id, semester_id, subject_id, start_date, end_date, teacher_id)
        subjects = service.get_subject_breakdown(db, program_id, semester_id, start_date, end_date, teacher_id)
        ranking = service.get_student_ranking(db, program_id, semester_id, subject_id, start_date, end_date, teacher_id, limit=limit)
        payload = {"trends": trends, "subjects": subjects, "ranking": ranking}
        if format == "csv":
            header = "user_id,user_name,total_days,present,late,absent,excused,percentage\n"
            rows = "\n".join([f"{r['user_id']},{r['user_name']},{r['total_days']},{r['present']},{r['late']},{r['absent']},{r.get('excused',0)},{r['percentage']}" for r in ranking])
            csv = header + rows
            return ResponseHandler.success(data={"csv": csv, "json": payload}, message="Dashboard export (csv in data.csv)")
        return ResponseHandler.success(data=payload, message="Dashboard export retrieved successfully")
    except Exception as ex:
        logger.error(f"[export_dashboard] Error: {ex}")
        return ResponseHandler.bad_request(message=str(ex))
