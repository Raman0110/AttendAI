import asyncio
import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from app.core.config import get_settings
from app.core.exceptions import AppException

from app.modules.face_encoding.FaceEncodingController import router as face_encoding_router
from app.modules.attendance.AttendanceController import router as attendance_router
from app.modules.auth.AuthController import router as auth_router
from app.modules.dashboard.DashboardController import router as dashboard_router
from app.modules.program.ProgramController import router as program_router
from app.modules.semester.SemesterController import router as semester_router
from app.modules.authorization.ModuleController import router as module_router
from app.modules.authorization.PermissionController import router as permission_router
from app.modules.authorization.ModulePermissionController import router as module_permission_router
from app.modules.authorization.RoleModulePermissionController import router as role_module_permission_router
from app.modules.teacher_assignment.TeacherAssignmentController import router as teacher_assignment_router
from app.modules.program_semester.ProgramSemesterController import router as program_semester_router
from app.modules.program_semester_subject.ProgramSemesterSubjectController import router as program_semester_subject_router
from app.modules.program_semester_subject.ProgramSemesterSubjectController import program_router as program_subject_mappings_router
from app.modules.class_session.ClassSessionController import router as class_session_router
from app.modules.class_schedule.ScheduleController import router as schedule_router
from app.modules.subject.SubjectController import router as subject_router
from app.modules.email_setting.EmailSettingController import router as email_setting_router
from app.modules.email_template.EmailTemplateController import router as email_template_router
from app.modules.notice.NoticeController import router as notice_router
from app.modules.leave.LeaveController import router as leave_router
from app.modules.holiday.HolidayController import router as holiday_router
from app.modules.notification.NotificationController import router as notification_router
from app.modules.audit.AuditController import router as audit_router
from app.core.face_analyzer import FaceAnalyzer
from app.seed import seed


settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    try:
        seed()
    except Exception as e:
        logging.getLogger(__name__).warning(f"Seed skipped: {e}")
    try:
        # Run warmup in thread to avoid blocking the async event loop (model ~300MB)
        await asyncio.to_thread(FaceAnalyzer.get_instance().warmup)
    except Exception as e:
        logging.getLogger(__name__).warning(f"Face model warmup failed: {e}")
    # Embedded async email worker (EMAIL_WORKER_EMBEDDED=false to run it
    # manually via start_email_worker.bat instead).
    email_task = None
    email_stop = None
    if get_settings().EMAIL_WORKER_EMBEDDED:
        try:
            from app.workers.email_consumer import run_forever
            email_stop = asyncio.Event()
            email_task = asyncio.create_task(run_forever(email_stop))
            logging.getLogger(__name__).info("Embedded email worker started")
        except Exception as e:
            logging.getLogger(__name__).warning(f"Embedded email worker disabled: {e}")
    yield
    if email_task is not None:
        try:
            if email_stop is not None:
                email_stop.set()
            email_task.cancel()
            await email_task
        except asyncio.CancelledError:
            pass
        except Exception as e:
            logging.getLogger(__name__).warning(f"Embedded email worker stop: {e}")


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="AttendAI - Face Recognition Attendance System",
    lifespan=lifespan,
)


@app.exception_handler(AppException)
async def app_exception_handler(request: Request, exc: AppException):
    return JSONResponse(
        status_code=exc.status_code,
        content={"success": False, "message": exc.message, "details": exc.details},
    )


app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_ORIGINS,
    allow_credentials=settings.CORS_ALLOW_CREDENTIALS,
    allow_methods=settings.CORS_ALLOW_METHODS,
    allow_headers=settings.CORS_ALLOW_HEADERS,
)

app.include_router(auth_router)
app.include_router(face_encoding_router)
app.include_router(attendance_router)
app.include_router(dashboard_router)
app.include_router(program_router)
app.include_router(semester_router)
app.include_router(module_router)
app.include_router(permission_router)
app.include_router(module_permission_router)
app.include_router(role_module_permission_router)
app.include_router(teacher_assignment_router)
app.include_router(program_semester_router)
app.include_router(program_semester_subject_router)
app.include_router(program_subject_mappings_router)
app.include_router(class_session_router)
app.include_router(schedule_router)
app.include_router(subject_router)
app.include_router(email_setting_router)
app.include_router(email_template_router)
app.include_router(notice_router)
app.include_router(leave_router)
app.include_router(holiday_router)
app.include_router(notification_router)
app.include_router(audit_router)


from fastapi import WebSocket, WebSocketDisconnect, Query

@app.websocket("/ws/notifications")
async def ws_notifications(websocket: WebSocket, token: str = Query(None)):
    from app.modules.notification.NotificationWsController import websocket_endpoint
    await websocket_endpoint(websocket, token)


@app.get("/health")
def health():
    return {"status": "healthy"}


@app.get("/api")
def api_root():
    return {
        "message": "AttendAI API",
        "version": settings.APP_VERSION,
        "docs": "/docs"
    }


# Keep legacy "/" for dev when no frontend built; when dist exists, serve UI via StaticFiles
_frontend_dist = Path(__file__).resolve().parents[3] / "Frontend" / "dist"
if _frontend_dist.exists():
    # Only mount if dist exists - serves index.html at "/" and assets; /api/* and /health remain API
    app.mount("/", StaticFiles(directory=str(_frontend_dist), html=True), name="frontend")
else:

    @app.get("/")
    def root():
        return {
            "message": "AttendAI API",
            "version": settings.APP_VERSION,
            "docs": "/docs"
        }
