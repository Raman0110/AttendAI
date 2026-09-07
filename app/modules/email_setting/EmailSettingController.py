import logging

from fastapi import Depends
from app.shared.api_router import ApiRouter
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import require_role
from app.modules.auth.User import User
from app.shared.api_response import ApiResponse
from app.shared.response_handler import ResponseHandler
from app.modules.email_setting.Dtos.EmailSettingRequestDto import EmailSettingUpdateRequestDto, TestEmailRequestDto
from app.modules.email_setting.Dtos.EmailSettingResponseDto import EmailSettingResponseDto
from app.modules.email_setting.EmailSettingService import EmailSettingService

logger = logging.getLogger(__name__)

router = ApiRouter(prefix="/api/email-settings", tags=["Email Settings"])
service = EmailSettingService()


@router.get("", response_model=ApiResponse[EmailSettingResponseDto])
def get_settings(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(["admin"])),
):
    try:
        settings = service.get(db)
        return ResponseHandler.success(data=settings, message="Email settings retrieved successfully")
    except Exception as ex:
        logger.error(f"[get_email_settings] Error: {ex}")
        return ResponseHandler.bad_request(message=str(ex))


@router.put("", response_model=ApiResponse[EmailSettingResponseDto])
def update_settings(
    payload: EmailSettingUpdateRequestDto,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(["admin"])),
):
    try:
        settings = service.save(db, payload)
        return ResponseHandler.success(data=settings, message="Email settings saved successfully")
    except Exception as ex:
        logger.error(f"[update_email_settings] Error: {ex}")
        return ResponseHandler.bad_request(message=str(ex))


@router.post("/test", response_model=ApiResponse)
def test_settings(
    payload: TestEmailRequestDto,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(["admin"])),
):
    try:
        result = service.test(db, payload)
        return ResponseHandler.success(data=result, message="Test email sent successfully")
    except Exception as ex:
        logger.error(f"[test_email_settings] Error: {ex}")
        return ResponseHandler.bad_request(message=str(ex))