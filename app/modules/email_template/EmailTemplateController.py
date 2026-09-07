import logging
from typing import List, Optional
from uuid import UUID

from fastapi import Depends, Query
from app.shared.api_router import ApiRouter
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import require_role
from app.modules.auth.User import User
from app.shared.api_response import ApiResponse
from app.shared.response_handler import ResponseHandler
from app.modules.email_template.Dtos.EmailTemplateRequestDto import (
    EmailTemplateCreateRequestDto,
    EmailTemplateUpdateRequestDto,
    SendEmailRequestDto,
)
from app.modules.email_template.Dtos.EmailTemplateResponseDto import (
    EmailTemplateResponseDto,
    SendEmailResultDto,
)
from app.modules.email_template.EmailTemplateService import EmailTemplateService

logger = logging.getLogger(__name__)

router = ApiRouter(prefix="/api/email-templates", tags=["Email Templates"])
service = EmailTemplateService()


@router.get("", response_model=ApiResponse[List[EmailTemplateResponseDto]])
def list_templates(
    template_type: Optional[str] = Query(None, description="Filter by template type (absent, late, welcome, notice)"),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(["admin"])),
):
    try:
        templates = service.get_all(db, template_type)
        return ResponseHandler.success(data=templates, message="Email templates retrieved successfully")
    except Exception as ex:
        logger.error(f"[list_email_templates] Error: {ex}")
        return ResponseHandler.bad_request(message=str(ex))


@router.get("/{template_id}", response_model=ApiResponse[EmailTemplateResponseDto])
def get_template(
    template_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(["admin"])),
):
    try:
        template = service.get_by_id(db, template_id)
        return ResponseHandler.success(data=template, message="Email template retrieved successfully")
    except Exception as ex:
        logger.error(f"[get_email_template] Error: {ex}")
        return ResponseHandler.bad_request(message=str(ex))


@router.post("", response_model=ApiResponse[EmailTemplateResponseDto])
def create_template(
    payload: EmailTemplateCreateRequestDto,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(["admin"])),
):
    try:
        template = service.create(db, payload)
        return ResponseHandler.created(data=template, message="Email template created successfully")
    except Exception as ex:
        logger.error(f"[create_email_template] Error: {ex}")
        return ResponseHandler.bad_request(message=str(ex))


@router.put("/{template_id}", response_model=ApiResponse[EmailTemplateResponseDto])
def update_template(
    template_id: UUID,
    payload: EmailTemplateUpdateRequestDto,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(["admin"])),
):
    try:
        template = service.update(db, template_id, payload)
        return ResponseHandler.success(data=template, message="Email template updated successfully")
    except Exception as ex:
        logger.error(f"[update_email_template] Error: {ex}")
        return ResponseHandler.bad_request(message=str(ex))


@router.delete("/{template_id}", response_model=ApiResponse)
def delete_template(
    template_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(["admin"])),
):
    try:
        service.delete(db, template_id)
        return ResponseHandler.deleted(message="Email template deleted successfully")
    except Exception as ex:
        logger.error(f"[delete_email_template] Error: {ex}")
        return ResponseHandler.bad_request(message=str(ex))


@router.post("/send", response_model=ApiResponse[SendEmailResultDto])
def send_template(
    payload: SendEmailRequestDto,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(["admin"])),
):
    try:
        result = service.send(db, payload)
        return ResponseHandler.success(data=result, message=f"Email sent to {result.sent} recipient(s)")
    except Exception as ex:
        logger.error(f"[send_email_template] Error: {ex}")
        return ResponseHandler.bad_request(message=str(ex))