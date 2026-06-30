from uuid import UUID
from typing import List, Optional
from sqlalchemy.orm import Session
from app.api.repositories.semester_repository import SemesterRepository
from app.models.semester import Semester
from app.shared.schemas.semester_schema import SemesterCreate, SemesterUpdate, SemesterResponse
from app.core.exceptions import RecordNotFound, DuplicateRecord


class SemesterService:
    """Service for Semester LOV operations"""

    def __init__(self, semester_repo: SemesterRepository):
        self.semester_repo = semester_repo

    def create_semester(self, semester_data: SemesterCreate) -> SemesterResponse:
        """Create a new semester"""
        existing = self.semester_repo.get_by_code(semester_data.code)
        if existing:
            raise DuplicateRecord(f"Semester with code {semester_data.code} already exists")
        
        semester = self.semester_repo.create(
            name=semester_data.name,
            code=semester_data.code,
            description=semester_data.description,
            sort_order=semester_data.sort_order,
            is_active=True
        )
        self.semester_repo.db.commit()
        return SemesterResponse.model_validate(semester)

    def get_semester_by_id(self, semester_id: UUID) -> SemesterResponse:
        """Get semester by ID"""
        semester = self.semester_repo.get_by_id(semester_id)
        if not semester:
            raise RecordNotFound(f"Semester with ID {semester_id} not found")
        return SemesterResponse.model_validate(semester)

    def get_all_semesters(self) -> List[SemesterResponse]:
        """Get all semesters"""
        semesters = self.semester_repo.get_all()
        return [SemesterResponse.model_validate(s) for s in semesters]

    def get_active_semesters(self) -> List[SemesterResponse]:
        """Get all active semesters"""
        semesters = self.semester_repo.get_active_semesters()
        return [SemesterResponse.model_validate(s) for s in semesters]

    def update_semester(self, semester_id: UUID, semester_data: SemesterUpdate) -> SemesterResponse:
        """Update a semester"""
        semester = self.semester_repo.get_by_id(semester_id)
        if not semester:
            raise RecordNotFound(f"Semester with ID {semester_id} not found")
        
        if semester_data.code and semester_data.code != semester.code:
            existing = self.semester_repo.get_by_code(semester_data.code)
            if existing:
                raise DuplicateRecord(f"Semester with code {semester_data.code} already exists")
        
        update_data = semester_data.model_dump(exclude_unset=True)
        semester = self.semester_repo.update(semester_id, **update_data)
        self.semester_repo.db.commit()
        return SemesterResponse.model_validate(semester)

    def delete_semester(self, semester_id: UUID) -> None:
        """Delete a semester (soft delete)"""
        semester = self.semester_repo.get_by_id(semester_id)
        if not semester:
            raise RecordNotFound(f"Semester with ID {semester_id} not found")
        self.semester_repo.delete(semester_id)
        self.semester_repo.db.commit()
