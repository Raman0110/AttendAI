from typing import List
from uuid import UUID
from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session
from app.api.services.face_encoding_service import FaceEncodingService
from app.core.database import get_db
from app.shared.api_response import ApiResponse
from app.shared.schemas.face_encoding_schema import (
    FaceEncodingCreate, 
    FaceEncodingResponse, 
    FaceEncodingUpdate
)

router = APIRouter(prefix="/face-encodings", tags=["Face Encodings"])
service = FaceEncodingService()

@router.get("/student/{student_id}", response_model=ApiResponse[List[FaceEncodingResponse]])
def get_by_student(student_id: UUID, db: Session = Depends(get_db)):
    encodings = service.get_by_student(db, student_id)
    return ApiResponse(data=encodings, message="Face encodings retrieved successfully")

@router.get("/{encoding_id}", response_model=ApiResponse[FaceEncodingResponse])
def get_by_id(encoding_id: UUID, db: Session = Depends(get_db)):
    encoding = service.get_by_id(db, encoding_id)
    return ApiResponse(data=encoding, message="Face encoding retrieved successfully")

@router.post("", response_model=ApiResponse[FaceEncodingResponse], status_code=status.HTTP_201_CREATED)
def create(payload: FaceEncodingCreate, db: Session = Depends(get_db)):
    encoding = service.create(db, payload)
    return ApiResponse(data=encoding, message="Face encoding created successfully")

@router.put("/{encoding_id}", response_model=ApiResponse[FaceEncodingResponse])
def update(encoding_id: UUID, payload: FaceEncodingUpdate, db: Session = Depends(get_db)):
    encoding = service.update(db, encoding_id, payload)
    return ApiResponse(data=encoding, message="Face encoding updated successfully")

@router.delete("/{encoding_id}", response_model=ApiResponse[None], status_code=status.HTTP_200_OK)
def delete(encoding_id: UUID, db: Session = Depends(get_db)):
    service.delete(db, encoding_id)
    return ApiResponse(data=None, message="Face encoding deleted successfully")