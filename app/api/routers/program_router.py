from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, status
from typing import List
from app.api.repositories.program_repository import ProgramRepository
from app.api.services.program_service import ProgramService
from app.shared.api_response import ApiResponse
from app.shared.schemas.program_schema import ProgramCreate, ProgramUpdate, ProgramResponse
from app.core.database import get_db
from sqlalchemy.orm import Session

router = APIRouter(prefix="/api/v1/programs", tags=["Programs"])


def get_program_service(db: Session = Depends(get_db)) -> ProgramService:
    """Dependency to inject ProgramService"""
    repo = ProgramRepository(db)
    return ProgramService(repo)


@router.post("", response_model=ApiResponse[ProgramResponse], status_code=status.HTTP_201_CREATED)
def create_program(
    program_data: ProgramCreate,
    service: ProgramService = Depends(get_program_service)
):
    """Create a new program"""
    try:
        program = service.create_program(program_data)
        return ApiResponse(success=True, message="Program created successfully", data=program)
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@router.get("", response_model=ApiResponse[List[ProgramResponse]])
def get_all_programs(
    service: ProgramService = Depends(get_program_service)
):
    """Get all programs"""
    try:
        programs = service.get_all_programs()
        return ApiResponse(success=True, message="Programs retrieved successfully", data=programs)
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@router.get("/active", response_model=ApiResponse[List[ProgramResponse]])
def get_active_programs(
    service: ProgramService = Depends(get_program_service)
):
    """Get all active programs"""
    try:
        programs = service.get_active_programs()
        return ApiResponse(success=True, message="Active programs retrieved successfully", data=programs)
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@router.get("/{program_id}", response_model=ApiResponse[ProgramResponse])
def get_program(
    program_id: UUID,
    service: ProgramService = Depends(get_program_service)
):
    """Get a specific program by ID"""
    try:
        program = service.get_program_by_id(program_id)
        return ApiResponse(success=True, message="Program retrieved successfully", data=program)
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))


@router.put("/{program_id}", response_model=ApiResponse[ProgramResponse])
def update_program(
    program_id: UUID,
    program_data: ProgramUpdate,
    service: ProgramService = Depends(get_program_service)
):
    """Update a program"""
    try:
        program = service.update_program(program_id, program_data)
        return ApiResponse(success=True, message="Program updated successfully", data=program)
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@router.delete("/{program_id}", response_model=ApiResponse)
def delete_program(
    program_id: UUID,
    service: ProgramService = Depends(get_program_service)
):
    """Delete a program"""
    try:
        service.delete_program(program_id)
        return ApiResponse(success=True, message="Program deleted successfully")
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
