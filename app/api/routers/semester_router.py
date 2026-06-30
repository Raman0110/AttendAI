from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, status
from typing import List
from app.api.repositories.semester_repository import SemesterRepository
from app.api.services.semester_service import SemesterService
from app.shared.api_response import ApiResponse
from app.shared.schemas.semester_schema import SemesterCreate, SemesterUpdate, SemesterResponse
from app.core.database import get_db
from app.core.dependencies import get_current_active_user, require_role
from app.models.user import User
from sqlalchemy.orm import Session

router = APIRouter(prefix="/api/v1/semesters", tags=["Semesters"])


def get_semester_service(db: Session = Depends(get_db)) -> SemesterService:
    """Dependency to inject SemesterService"""
    repo = SemesterRepository(db)
    return SemesterService(repo)


@router.post("", response_model=ApiResponse[SemesterResponse], status_code=status.HTTP_201_CREATED)
def create_semester(
    semester_data: SemesterCreate,
    service: SemesterService = Depends(get_semester_service),
    current_user: User = Depends(require_role(["admin"]))
):
    """Create a new semester"""
    try:
        semester = service.create_semester(semester_data)
        return ApiResponse(success=True, message="Semester created successfully", data=semester)
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@router.get("", response_model=ApiResponse[List[SemesterResponse]])
def get_all_semesters(
    service: SemesterService = Depends(get_semester_service),
    current_user: User = Depends(get_current_active_user)
):
    """Get all semesters"""
    try:
        semesters = service.get_all_semesters()
        return ApiResponse(success=True, message="Semesters retrieved successfully", data=semesters)
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@router.get("/active", response_model=ApiResponse[List[SemesterResponse]])
def get_active_semesters(
    service: SemesterService = Depends(get_semester_service),
    current_user: User = Depends(get_current_active_user)
):
    """Get all active semesters"""
    try:
        semesters = service.get_active_semesters()
        return ApiResponse(success=True, message="Active semesters retrieved successfully", data=semesters)
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@router.get("/{semester_id}", response_model=ApiResponse[SemesterResponse])
def get_semester(
    semester_id: UUID,
    service: SemesterService = Depends(get_semester_service),
    current_user: User = Depends(get_current_active_user)
):
    """Get a specific semester by ID"""
    try:
        semester = service.get_semester_by_id(semester_id)
        return ApiResponse(success=True, message="Semester retrieved successfully", data=semester)
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))


@router.put("/{semester_id}", response_model=ApiResponse[SemesterResponse])
def update_semester(
    semester_id: UUID,
    semester_data: SemesterUpdate,
    service: SemesterService = Depends(get_semester_service),
    current_user: User = Depends(require_role(["admin"]))
):
    """Update a semester"""
    try:
        semester = service.update_semester(semester_id, semester_data)
        return ApiResponse(success=True, message="Semester updated successfully", data=semester)
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@router.delete("/{semester_id}", response_model=ApiResponse)
def delete_semester(
    semester_id: UUID,
    service: SemesterService = Depends(get_semester_service),
    current_user: User = Depends(require_role(["admin"]))
):
    """Delete a semester"""
    try:
        service.delete_semester(semester_id)
        return ApiResponse(success=True, message="Semester deleted successfully")
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
