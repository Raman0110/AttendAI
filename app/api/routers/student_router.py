from typing import List
from uuid import UUID
from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.api.services.student_service import StudentService
from app.core.database import get_db
from app.core.dependencies import get_current_active_user, require_role
from app.models.user import User
from app.shared.api_response import ApiResponse
from app.shared.schemas.student_schema import StudentCreate, StudentResponse, StudentUpdate

router = APIRouter(prefix="/students", tags=["Students"])
service = StudentService()

@router.get("", response_model=ApiResponse[List[StudentResponse]])
def get_all(
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)  # Any logged-in user
):
    students = service.get_all(db, skip=skip, limit=limit)
    return ApiResponse(data=students, message="Students retrieved successfully")

@router.get("/{student_id}", response_model=ApiResponse[StudentResponse])
def get_by_id(
    student_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    student = service.get_by_id(db, student_id)
    return ApiResponse(data=student, message="Student retrieved successfully")

@router.post("", response_model=ApiResponse[StudentResponse], status_code=status.HTTP_201_CREATED)
def create(
    payload: StudentCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(["admin", "teacher"]))  # Admin or teacher only
):
    student = service.create(db, payload)
    return ApiResponse(data=student, message="Student created successfully")

@router.put("/{student_id}", response_model=ApiResponse[StudentResponse])
def update(
    student_id: UUID,
    payload: StudentUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(["admin", "teacher"]))
):
    student = service.update(db, student_id, payload)
    return ApiResponse(data=student, message="Student updated successfully")

@router.delete("/{student_id}", response_model=ApiResponse[None], status_code=status.HTTP_200_OK)
def delete(
    student_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(["admin"]))  # Admin only
):
    service.delete(db, student_id)
    return ApiResponse(data=None, message="Student deleted successfully")