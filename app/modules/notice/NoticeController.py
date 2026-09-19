import logging

from fastapi import Depends, BackgroundTasks, Request
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import require_role
from app.modules.auth.User import User
from app.modules.teacher_assignment.TeacherAssignmentRepository import TeacherAssignmentRepository
from app.shared.api_router import ApiRouter
from app.shared.api_response import ApiResponse
from app.shared.response_handler import ResponseHandler
from app.modules.email_template.Dtos.EmailTemplateRequestDto import SendNoticeRequestDto
from app.modules.email_template.Dtos.EmailTemplateResponseDto import SendEmailResultDto
from app.modules.email_template.EmailTemplateService import EmailTemplateService
from app.modules.audit.AuditService import AuditService

logger = logging.getLogger(__name__)

router = ApiRouter(prefix="/api/notices", tags=["Notices"])
service = EmailTemplateService()
assignment_repo = TeacherAssignmentRepository()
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


@router.post("/send", response_model=ApiResponse[SendEmailResultDto])
def send_notice(
    request: Request,
    background_tasks: BackgroundTasks,
    payload: SendNoticeRequestDto,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(["admin", "teacher"])),
):
    try:
        if current_user.role != "admin":
            if payload.recipients.scope != "classes":
                return ResponseHandler.bad_request(message="Teachers can only send notices to their assigned classes")
            allowed = {(a.program_id, a.semester_id) for a in assignment_repo.get_by_teacher(db, current_user.id)}
            requested = {(c.program_id, c.semester_id) for c in payload.recipients.class_ids or []}
            if not requested:
                return ResponseHandler.bad_request(message="Select at least one class")
            if not requested.issubset(allowed):
                return ResponseHandler.bad_request(message="You can only send notices to classes assigned to you")

        result = service.send_notice(db, payload)
        _audit(request, background_tasks, current_user, "SEND_NOTICE", "notice", None, None, {"subject": payload.subject, "recipients": str(payload.recipients.scope), "sent": result.sent})
        return ResponseHandler.success(data=result, message=f"Notice sent to {result.sent} recipient(s) (email queued)")
    except Exception as ex:
        logger.error(f"[send_notice] Error: {ex}")
        return ResponseHandler.bad_request(message=str(ex))