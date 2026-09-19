from typing import List
from uuid import UUID

from sqlalchemy.orm import Session

from app.core.exceptions import BadRequestException, NotFoundException
from app.core.unit_of_work import UnitOfWork
from app.modules.program_semester_subject.Contracts.IProgramSemesterSubjectService import IProgramSemesterSubjectService
from app.modules.program_semester_subject.Contracts.IProgramSemesterSubjectRepository import IProgramSemesterSubjectRepository
from app.modules.program_semester_subject.Dtos.ProgramSemesterSubjectResponseDto import ProgramSemesterSubjectResponseDto
from app.modules.program_semester_subject.Mappers.ProgramSemesterSubjectMapper import ProgramSemesterSubjectMapper
from app.modules.program_semester_subject.ProgramSemesterSubject import ProgramSemesterSubject
from app.modules.program_semester_subject.ProgramSemesterSubjectRepository import ProgramSemesterSubjectRepository


class ProgramSemesterSubjectService(IProgramSemesterSubjectService):

    def __init__(self):
        self._repo: IProgramSemesterSubjectRepository = ProgramSemesterSubjectRepository()

    def get_by_program(self, db: Session, program_id: UUID) -> List[ProgramSemesterSubjectResponseDto]:
        rows = self._repo.get_by_program(db, program_id)
        return [ProgramSemesterSubjectMapper.to_response(r) for r in rows]

    def get_by_program_semester(self, db: Session, program_id: UUID, semester_id: UUID) -> List[ProgramSemesterSubjectResponseDto]:
        rows = self._repo.get_by_program_semester(db, program_id, semester_id)
        return [ProgramSemesterSubjectMapper.to_response(r) for r in rows]

    def bulk_assign(self, db: Session, program_id: UUID, semester_id: UUID, subject_ids: List[UUID]) -> List[ProgramSemesterSubjectResponseDto]:
        from app.modules.program_semester.ProgramSemesterRepository import ProgramSemesterRepository

        # Hierarchy guard: semester must belong to the program first
        link = ProgramSemesterRepository().get_by_program_semester(db, program_id, semester_id)
        if not link:
            raise BadRequestException("Semester is not assigned to this program. Assign the semester to the program first.")

        results = []
        with UnitOfWork(db) as uow:
            for subject_id in subject_ids:
                # Deleted = gone: only active blocks. Fresh INSERT allowed for reuse.
                existing = self._repo.get_by_triple(db, program_id, semester_id, subject_id)
                if existing:
                    continue
                row = ProgramSemesterSubject(program_id=program_id, semester_id=semester_id, subject_id=subject_id)
                self._repo.add(db, row)
                results.append(row)
            uow.commit()
        return [ProgramSemesterSubjectMapper.to_response(r) for r in results]

    def unassign(self, db: Session, mapping_id: UUID) -> None:
        row = self._repo.get_by_id(db, mapping_id)
        if not row:
            raise NotFoundException(f"Program semester subject mapping with id {mapping_id} not found")
        with UnitOfWork(db) as uow:
            self._repo.soft_delete(db, row)
            uow.commit()

    def clear_semester(self, db: Session, program_id: UUID, semester_id: UUID) -> None:
        rows = self._repo.get_by_program_semester(db, program_id, semester_id)
        with UnitOfWork(db) as uow:
            for r in rows:
                self._repo.soft_delete(db, r)
            uow.commit()
