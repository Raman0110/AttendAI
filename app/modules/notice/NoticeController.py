import logging

from fastapi import Depends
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

logger = logging.getLogger(__name__)

router = ApiRouter(prefix="/api/notices", tags=["Notices"])
service = EmailTemplateService()
assignment_repo = TeacherAssignmentRepository()


@router.post("/send", response_model=ApiResponse[SendEmailResultDto])
def send_notice(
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
        return ResponseHandler.success(data=result, message=f"Notice sent to {result.sent} recipient(s)")
    except Exception as ex:
        logger.error(f"[send_notice] Error: {ex}")
        return ResponseHandler.bad_request(message=str(ex))