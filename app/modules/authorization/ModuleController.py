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
from app.modules.authorization.Dtos.ModuleRequestDto import ModuleCreateRequestDto, ModuleUpdateRequestDto
from app.modules.authorization.Dtos.ModuleResponseDto import ModuleResponseDto
from app.modules.authorization.ModuleService import ModuleService

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/modules", tags=["Authorization Modules"])
service = ModuleService()


@router.get("", response_model=ApiResponse[List[ModuleResponseDto]])
def get_all(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    try:
        modules = service.get_all(db)
        return ResponseHandler.success(data=modules, message="Modules retrieved successfully")
    except Exception as ex:
        logger.error(f"[get_all_modules] Error: {ex}")
        return ResponseHandler.bad_request(message=str(ex))


@router.get("/{module_id}", response_model=ApiResponse[ModuleResponseDto])
def get_by_id(
    module_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    try:
        module = service.get_by_id(db, module_id)
        return ResponseHandler.success(data=module, message="Module retrieved successfully")
    except Exception as ex:
        logger.error(f"[get_module] Error: {ex}")
        return ResponseHandler.bad_request(message=str(ex))


@router.post("", response_model=ApiResponse[ModuleResponseDto], status_code=status.HTTP_201_CREATED)
def create(
    payload: ModuleCreateRequestDto,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    try:
        module = service.create(db, payload)
        return ResponseHandler.created(data=module, message="Module created successfully")
    except Exception as ex:
        logger.error(f"[create_module] Error: {ex}")
        return ResponseHandler.bad_request(message=str(ex))


@router.put("/{module_id}", response_model=ApiResponse[ModuleResponseDto])
def update(
    module_id: UUID,
    payload: ModuleUpdateRequestDto,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    try:
        module = service.update(db, module_id, payload)
        return ResponseHandler.success(data=module, message="Module updated successfully")
    except Exception as ex:
        logger.error(f"[update_module] Error: {ex}")
        return ResponseHandler.bad_request(message=str(ex))


@router.delete("/{module_id}", response_model=ApiResponse)
def delete(
    module_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    try:
        service.delete(db, module_id)
        return ResponseHandler.deleted(message="Module deleted successfully")
    except Exception as ex:
        logger.error(f"[delete_module] Error: {ex}")
        return ResponseHandler.bad_request(message=str(ex))
