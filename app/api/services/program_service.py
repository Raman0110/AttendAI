from uuid import UUID
from typing import List, Optional
from sqlalchemy.orm import Session
from app.api.repositories.program_repository import ProgramRepository
from app.models.program import Program
from app.shared.schemas.program_schema import ProgramCreate, ProgramUpdate, ProgramResponse
from app.core.exceptions import RecordNotFound, DuplicateRecord


class ProgramService:
    """Service for Program LOV operations"""

    def __init__(self, program_repo: ProgramRepository):
        self.program_repo = program_repo

    def create_program(self, program_data: ProgramCreate) -> ProgramResponse:
        """Create a new program"""
        # Check for duplicate code
        existing = self.program_repo.get_by_code(program_data.code)
        if existing:
            raise DuplicateRecord(f"Program with code {program_data.code} already exists")
        
        program = self.program_repo.create(
            name=program_data.name,
            code=program_data.code,
            description=program_data.description,
            sort_order=program_data.sort_order,
            is_active=True
        )
        self.program_repo.db.commit()
        return ProgramResponse.model_validate(program)

    def get_program_by_id(self, program_id: UUID) -> ProgramResponse:
        """Get program by ID"""
        program = self.program_repo.get_by_id(program_id)
        if not program:
            raise RecordNotFound(f"Program with ID {program_id} not found")
        return ProgramResponse.model_validate(program)

    def get_all_programs(self) -> List[ProgramResponse]:
        """Get all programs"""
        programs = self.program_repo.get_all()
        return [ProgramResponse.model_validate(p) for p in programs]

    def get_active_programs(self) -> List[ProgramResponse]:
        """Get all active programs"""
        programs = self.program_repo.get_active_programs()
        return [ProgramResponse.model_validate(p) for p in programs]

    def update_program(self, program_id: UUID, program_data: ProgramUpdate) -> ProgramResponse:
        """Update a program"""
        program = self.program_repo.get_by_id(program_id)
        if not program:
            raise RecordNotFound(f"Program with ID {program_id} not found")
        
        # Check for duplicate code if changing code
        if program_data.code and program_data.code != program.code:
            existing = self.program_repo.get_by_code(program_data.code)
            if existing:
                raise DuplicateRecord(f"Program with code {program_data.code} already exists")
        
        update_data = program_data.model_dump(exclude_unset=True)
        program = self.program_repo.update(program_id, **update_data)
        self.program_repo.db.commit()
        return ProgramResponse.model_validate(program)

    def delete_program(self, program_id: UUID) -> None:
        """Delete a program (soft delete)"""
        program = self.program_repo.get_by_id(program_id)
        if not program:
            raise RecordNotFound(f"Program with ID {program_id} not found")
        self.program_repo.delete(program_id)
        self.program_repo.db.commit()
