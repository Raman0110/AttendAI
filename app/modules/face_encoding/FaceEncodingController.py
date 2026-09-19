import logging
from typing import List
from uuid import UUID

from fastapi import Depends
from app.shared.api_router import ApiRouter
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_current_admin_user
from app.modules.auth.User import User
from app.shared.api_response import ApiResponse
from app.shared.response_handler import ResponseHandler
from app.modules.face_encoding.Dtos.FaceEncodingRequestDto import FaceEncodingCreateRequestDto, FaceEncodingCreateFromImageRequestDto, FaceEncodingUpdateRequestDto, FaceGuidanceRequestDto, FaceGuidanceResponseDto
from app.modules.face_encoding.Dtos.FaceEncodingResponseDto import FaceEncodingResponseDto
from app.modules.face_encoding.FaceEncodingService import FaceEncodingService

logger = logging.getLogger(__name__)

router = ApiRouter(prefix="/api/face-encodings", tags=["Face Encodings"])
service = FaceEncodingService()


@router.get("/user/{user_id}", response_model=ApiResponse[List[FaceEncodingResponseDto]])
def get_by_user(
    user_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_admin_user),
):
    try:
        encodings = service.get_by_user(db, user_id)
        return ResponseHandler.success(data=encodings, message="Face encodings retrieved successfully")
    except Exception as ex:
        logger.error(f"[get_by_user] Error: {ex}")
        return ResponseHandler.bad_request(message=str(ex))


@router.get("/{encoding_id}", response_model=ApiResponse[FaceEncodingResponseDto])
def get_by_id(
    encoding_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_admin_user),
):
    try:
        encoding = service.get_by_id(db, encoding_id)
        return ResponseHandler.success(data=encoding, message="Face encoding retrieved successfully")
    except Exception as ex:
        logger.error(f"[get_by_id] Error: {ex}")
        return ResponseHandler.bad_request(message=str(ex))


@router.post("", response_model=ApiResponse[FaceEncodingResponseDto])
def create(
    payload: FaceEncodingCreateRequestDto,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_admin_user),
):
    try:
        encoding = service.create(db, payload)
        return ResponseHandler.created(data=encoding, message="Face encoding created successfully")
    except Exception as ex:
        logger.error(f"[create] Error: {ex}")
        return ResponseHandler.bad_request(message=str(ex))


@router.post("/guidance", response_model=ApiResponse[FaceGuidanceResponseDto])
def guidance(
    payload: FaceGuidanceRequestDto,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_admin_user),
):
    try:
        result = service.guidance(db, payload)
        return ResponseHandler.success(data=result, message="Guidance retrieved")
    except Exception as ex:
        logger.error(f"[guidance] Error: {ex}")
        return ResponseHandler.bad_request(message=str(ex))


@router.post("/register-from-image", response_model=ApiResponse[FaceEncodingResponseDto])
def register_from_image(
    payload: FaceEncodingCreateFromImageRequestDto,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_admin_user),
):
    try:
        encoding = service.create_from_image(db, payload)
        return ResponseHandler.created(data=encoding, message="Face encoding created from image successfully")
    except Exception as ex:
        logger.error(f"[register_from_image] Error: {ex}")
        return ResponseHandler.bad_request(message=str(ex))


@router.put("/{encoding_id}", response_model=ApiResponse[FaceEncodingResponseDto])
def update(
    encoding_id: UUID,
    payload: FaceEncodingUpdateRequestDto,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_admin_user),
):
    try:
        encoding = service.update(db, encoding_id, payload)
        return ResponseHandler.success(data=encoding, message="Face encoding updated successfully")
    except Exception as ex:
        logger.error(f"[update] Error: {ex}")
        return ResponseHandler.bad_request(message=str(ex))


@router.delete("/{encoding_id}", response_model=ApiResponse)
def delete(
    encoding_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_admin_user),
):
    try:
        service.delete(db, encoding_id)
        return ResponseHandler.deleted(message="Face encoding deleted successfully")
    except Exception as ex:
        logger.error(f"[delete] Error: {ex}")
        return ResponseHandler.bad_request(message=str(ex))
