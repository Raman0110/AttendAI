from typing import List
from uuid import UUID

from sqlalchemy.orm import Session

from app.core.exceptions import ConflictException, NotFoundException
from app.core.unit_of_work import UnitOfWork
from app.modules.program_semester.Contracts.IProgramSemesterService import IProgramSemesterService
from app.modules.program_semester.Contracts.IProgramSemesterRepository import IProgramSemesterRepository
from app.modules.program_semester.Dtos.ProgramSemesterResponseDto import ProgramSemesterResponseDto
from app.modules.program_semester.Mappers.ProgramSemesterMapper import ProgramSemesterMapper
from app.modules.program_semester.ProgramSemesterRepository import ProgramSemesterRepository


class ProgramSemesterService(IProgramSemesterService):

    def __init__(self):
        self._repo: IProgramSemesterRepository = ProgramSemesterRepository()

    def get_by_program(self, db: Session, program_id: UUID) -> List[ProgramSemesterResponseDto]:
        assignments = self._repo.get_by_program(db, program_id)
        return [ProgramSemesterMapper.to_response(a) for a in assignments]

    def bulk_assign(self, db: Session, program_id: UUID, semester_ids: List[UUID]) -> List[ProgramSemesterResponseDto]:
        from app.modules.program_semester.ProgramSemester import ProgramSemester

        results = []
        with UnitOfWork(db) as uow:
            for semester_id in semester_ids:
                # Deleted = gone: only active blocks. Fresh INSERT allowed for reuse.
                existing = self._repo.get_by_program_semester(db, program_id, semester_id)
                if existing:
                    continue

                assignment = ProgramSemester(program_id=program_id, semester_id=semester_id)
                self._repo.add(db, assignment)
                results.append(assignment)
            uow.commit()
        return [ProgramSemesterMapper.to_response(a) for a in results]

    def unassign(self, db: Session, assignment_id: UUID) -> None:
        from app.modules.program_semester_subject.ProgramSemesterSubjectRepository import ProgramSemesterSubjectRepository

        assignment = self._repo.get_by_id(db, assignment_id)
        if not assignment:
            raise NotFoundException(f"Program semester assignment with id {assignment_id} not found")
        with UnitOfWork(db) as uow:
            self._repo.soft_delete(db, assignment)
            # Orphaned subject mappings of this program+semester go too (same transaction)
            for row in ProgramSemesterSubjectRepository().get_by_program_semester(db, assignment.program_id, assignment.semester_id):
                ProgramSemesterSubjectRepository().soft_delete(db, row)
            uow.commit()

    def clear(self, db: Session, program_id: UUID) -> None:
        from app.modules.program_semester_subject.ProgramSemesterSubjectRepository import ProgramSemesterSubjectRepository

        assignments = self._repo.get_by_program(db, program_id)
        pss_repo = ProgramSemesterSubjectRepository()
        with UnitOfWork(db) as uow:
            for a in assignments:
                self._repo.soft_delete(db, a)
                for row in pss_repo.get_by_program_semester(db, a.program_id, a.semester_id):
                    pss_repo.soft_delete(db, row)
            uow.commit()