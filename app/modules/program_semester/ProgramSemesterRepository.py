from typing import List, Optional
from uuid import UUID

from sqlalchemy.orm import Session, joinedload

from app.core.base_repository import BaseRepository
from app.modules.program_semester.Contracts.IProgramSemesterRepository import IProgramSemesterRepository
from app.modules.program_semester.ProgramSemester import ProgramSemester


class ProgramSemesterRepository(BaseRepository[ProgramSemester], IProgramSemesterRepository):

    def __init__(self):
        super().__init__(ProgramSemester)

    def get_by_program(self, db: Session, program_id: UUID) -> List[ProgramSemester]:
        return (
            db.query(ProgramSemester)
            .options(
                joinedload(ProgramSemester.program),
                joinedload(ProgramSemester.semester),
            )
            .filter(
                ProgramSemester.program_id == program_id,
                ProgramSemester.is_deleted == False,
            )
            .all()
        )

    def get_by_program_semester(
        self, db: Session, program_id: UUID, semester_id: UUID
    ) -> Optional[ProgramSemester]:
        # Deleted = gone: active-only. Partial index allows fresh reuse.
        return (
            db.query(ProgramSemester)
            .filter(
                ProgramSemester.program_id == program_id,
                ProgramSemester.semester_id == semester_id,
                ProgramSemester.is_deleted == False,
            )
            .first()
        )

    def get_by_id(self, db: Session, id: UUID) -> Optional[ProgramSemester]:
        return (
            db.query(ProgramSemester)
            .options(
                joinedload(ProgramSemester.program),
                joinedload(ProgramSemester.semester),
            )
            .filter(ProgramSemester.id == id, ProgramSemester.is_deleted == False)
            .first()
        )

    def get_all(self, db: Session, skip: int = 0, limit: int = 100) -> List[ProgramSemester]:
        return (
            db.query(ProgramSemester)
            .options(
                joinedload(ProgramSemester.program),
                joinedload(ProgramSemester.semester),
            )
            .filter(ProgramSemester.is_deleted == False)
            .offset(skip)
            .limit(limit)
            .all()
        )

    def add(self, db: Session, entity: ProgramSemester) -> ProgramSemester:
        return super().add(db, entity)

    def soft_delete(self, db: Session, entity: ProgramSemester) -> ProgramSemester:
        return super().soft_delete(db, entity)