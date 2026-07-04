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
from app.modules.authorization.Dtos.ModulePermissionRequestDto import ModulePermissionCreateRequestDto
from app.modules.authorization.Dtos.ModulePermissionResponseDto import ModulePermissionResponseDto
from app.modules.authorization.ModulePermissionService import ModulePermissionService

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/module-permissions", tags=["Authorization Module Permissions"])
service = ModulePermissionService()


@router.get("", response_model=ApiResponse[List[ModulePermissionResponseDto]])
def get_all(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    try:
        items = service.get_all(db)
        return ResponseHandler.success(data=items, message="Module permissions retrieved successfully")
    except Exception as ex:
        logger.error(f"[get_all_module_permissions] Error: {ex}")
        return ResponseHandler.bad_request(message=str(ex))


@router.get("/by-module/{module_id}", response_model=ApiResponse[List[ModulePermissionResponseDto]])
def get_by_module(
    module_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    try:
        items = service.get_by_module(db, module_id)
        return ResponseHandler.success(data=items, message="Module permissions retrieved successfully")
    except Exception as ex:
        logger.error(f"[get_by_module] Error: {ex}")
        return ResponseHandler.bad_request(message=str(ex))


@router.get("/{mp_id}", response_model=ApiResponse[ModulePermissionResponseDto])
def get_by_id(
    mp_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    try:
        item = service.get_by_id(db, mp_id)
        return ResponseHandler.success(data=item, message="Module permission retrieved successfully")
    except Exception as ex:
        logger.error(f"[get_module_permission] Error: {ex}")
        return ResponseHandler.bad_request(message=str(ex))


@router.post("", response_model=ApiResponse[ModulePermissionResponseDto], status_code=status.HTTP_201_CREATED)
def create(
    payload: ModulePermissionCreateRequestDto,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    try:
        item = service.create(db, payload)
        return ResponseHandler.created(data=item, message="Module permission created successfully")
    except Exception as ex:
        logger.error(f"[create_module_permission] Error: {ex}")
        return ResponseHandler.bad_request(message=str(ex))


@router.delete("/{mp_id}", response_model=ApiResponse)
def delete(
    mp_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    try:
        service.delete(db, mp_id)
        return ResponseHandler.deleted(message="Module permission deleted successfully")
    except Exception as ex:
        logger.error(f"[delete_module_permission] Error: {ex}")
        return ResponseHandler.bad_request(message=str(ex))
