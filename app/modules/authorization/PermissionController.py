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
from app.modules.authorization.Dtos.PermissionRequestDto import PermissionCreateRequestDto, PermissionUpdateRequestDto
from app.modules.authorization.Dtos.PermissionResponseDto import PermissionResponseDto
from app.modules.authorization.PermissionService import PermissionService

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/permissions", tags=["Authorization Permissions"])
service = PermissionService()


@router.get("", response_model=ApiResponse[List[PermissionResponseDto]])
def get_all(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    try:
        permissions = service.get_all(db)
        return ResponseHandler.success(data=permissions, message="Permissions retrieved successfully")
    except Exception as ex:
        logger.error(f"[get_all_permissions] Error: {ex}")
        return ResponseHandler.bad_request(message=str(ex))


@router.get("/{permission_id}", response_model=ApiResponse[PermissionResponseDto])
def get_by_id(
    permission_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    try:
        permission = service.get_by_id(db, permission_id)
        return ResponseHandler.success(data=permission, message="Permission retrieved successfully")
    except Exception as ex:
        logger.error(f"[get_permission] Error: {ex}")
        return ResponseHandler.bad_request(message=str(ex))


@router.post("", response_model=ApiResponse[PermissionResponseDto], status_code=status.HTTP_201_CREATED)
def create(
    payload: PermissionCreateRequestDto,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    try:
        permission = service.create(db, payload)
        return ResponseHandler.created(data=permission, message="Permission created successfully")
    except Exception as ex:
        logger.error(f"[create_permission] Error: {ex}")
        return ResponseHandler.bad_request(message=str(ex))


@router.put("/{permission_id}", response_model=ApiResponse[PermissionResponseDto])
def update(
    permission_id: UUID,
    payload: PermissionUpdateRequestDto,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    try:
        permission = service.update(db, permission_id, payload)
        return ResponseHandler.success(data=permission, message="Permission updated successfully")
    except Exception as ex:
        logger.error(f"[update_permission] Error: {ex}")
        return ResponseHandler.bad_request(message=str(ex))


@router.delete("/{permission_id}", response_model=ApiResponse)
def delete(
    permission_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    try:
        service.delete(db, permission_id)
        return ResponseHandler.deleted(message="Permission deleted successfully")
    except Exception as ex:
        logger.error(f"[delete_permission] Error: {ex}")
        return ResponseHandler.bad_request(message=str(ex))
