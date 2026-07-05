import logging
from typing import List
from uuid import UUID

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_current_active_user
from app.modules.auth.User import User
from app.shared.api_response import ApiResponse
from app.shared.response_handler import ResponseHandler
from app.modules.authorization.Dtos.RoleModulePermissionRequestDto import RoleModulePermissionCreateRequestDto
from app.modules.authorization.Dtos.RoleModulePermissionResponseDto import RoleModulePermissionResponseDto
from app.modules.authorization.RoleModulePermissionService import RoleModulePermissionService

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/role-module-permissions", tags=["Authorization Role Module Permissions"])
service = RoleModulePermissionService()


@router.get("/by-role/{role_id}", response_model=ApiResponse[List[RoleModulePermissionResponseDto]])
def get_by_role(
    role_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    try:
        items = service.get_by_role(db, role_id)
        return ResponseHandler.success(data=items, message="Role module permissions retrieved successfully")
    except Exception as ex:
        logger.error(f"[get_by_role] Error: {ex}")
        return ResponseHandler.bad_request(message=str(ex))


@router.get("/{rmp_id}", response_model=ApiResponse[RoleModulePermissionResponseDto])
def get_by_id(
    rmp_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    try:
        item = service.get_by_id(db, rmp_id)
        return ResponseHandler.success(data=item, message="Role module permission retrieved successfully")
    except Exception as ex:
        logger.error(f"[get_role_module_permission] Error: {ex}")
        return ResponseHandler.bad_request(message=str(ex))


@router.post("", response_model=ApiResponse[RoleModulePermissionResponseDto], status_code=status.HTTP_201_CREATED)
def create(
    payload: RoleModulePermissionCreateRequestDto,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    try:
        item = service.create(db, payload)
        return ResponseHandler.created(data=item, message="Role module permission created successfully")
    except Exception as ex:
        logger.error(f"[create_role_module_permission] Error: {ex}")
        return ResponseHandler.bad_request(message=str(ex))


@router.delete("/{rmp_id}", response_model=ApiResponse)
def delete(
    rmp_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    try:
        service.delete(db, rmp_id)
        return ResponseHandler.deleted(message="Role module permission deleted successfully")
    except Exception as ex:
        logger.error(f"[delete_role_module_permission] Error: {ex}")
        return ResponseHandler.bad_request(message=str(ex))
