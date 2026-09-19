from typing import List, Optional
from uuid import UUID

from sqlalchemy.orm import Session, joinedload

from app.core.base_repository import BaseRepository
from app.modules.program_semester_subject.Contracts.IProgramSemesterSubjectRepository import IProgramSemesterSubjectRepository
from app.modules.program_semester_subject.ProgramSemesterSubject import ProgramSemesterSubject


class ProgramSemesterSubjectRepository(BaseRepository[ProgramSemesterSubject], IProgramSemesterSubjectRepository):

    def __init__(self):
        super().__init__(ProgramSemesterSubject)

    def _with_joined(self, query):
        return query.options(
            joinedload(ProgramSemesterSubject.program),
            joinedload(ProgramSemesterSubject.semester),
            joinedload(ProgramSemesterSubject.subject),
        )

    def get_by_id(self, db: Session, id: UUID) -> Optional[ProgramSemesterSubject]:
        return (
            self._with_joined(db.query(ProgramSemesterSubject))
            .filter(ProgramSemesterSubject.id == id, ProgramSemesterSubject.is_deleted == False)
            .first()
        )

    def get_by_program(self, db: Session, program_id: UUID) -> List[ProgramSemesterSubject]:
        return (
            self._with_joined(db.query(ProgramSemesterSubject))
            .filter(
                ProgramSemesterSubject.program_id == program_id,
                ProgramSemesterSubject.is_deleted == False,
            )
            .all()
        )

    def get_by_program_semester(
        self, db: Session, program_id: UUID, semester_id: UUID
    ) -> List[ProgramSemesterSubject]:
        return (
            self._with_joined(db.query(ProgramSemesterSubject))
            .filter(
                ProgramSemesterSubject.program_id == program_id,
                ProgramSemesterSubject.semester_id == semester_id,
                ProgramSemesterSubject.is_deleted == False,
            )
            .all()
        )

    def get_by_triple(
        self, db: Session, program_id: UUID, semester_id: UUID, subject_id: UUID
    ) -> Optional[ProgramSemesterSubject]:
        # Deleted = gone: active-only. Partial index allows fresh reuse.
        return (
            db.query(ProgramSemesterSubject)
            .filter(
                ProgramSemesterSubject.program_id == program_id,
                ProgramSemesterSubject.semester_id == semester_id,
                ProgramSemesterSubject.subject_id == subject_id,
                ProgramSemesterSubject.is_deleted == False,
            )
            .first()
        )

    def add(self, db: Session, entity: ProgramSemesterSubject) -> ProgramSemesterSubject:
        return super().add(db, entity)

    def soft_delete(self, db: Session, entity: ProgramSemesterSubject) -> ProgramSemesterSubject:
        return super().soft_delete(db, entity)
