from typing import List, Optional
from uuid import UUID

from sqlalchemy.orm import Session, joinedload

from app.core.base_repository import BaseRepository
from app.modules.teacher_assignment.Contracts.ITeacherAssignmentRepository import ITeacherAssignmentRepository
from app.modules.teacher_assignment.TeacherAssignment import TeacherAssignment


class TeacherAssignmentRepository(BaseRepository[TeacherAssignment], ITeacherAssignmentRepository):

    def __init__(self):
        super().__init__(TeacherAssignment)

    def get_by_teacher(self, db: Session, teacher_id: UUID) -> List[TeacherAssignment]:
        return (
            db.query(TeacherAssignment)
            .options(
                joinedload(TeacherAssignment.teacher),
                joinedload(TeacherAssignment.program),
                joinedload(TeacherAssignment.semester),
                joinedload(TeacherAssignment.subject),
            )
            .filter(
                TeacherAssignment.teacher_id == teacher_id,
                TeacherAssignment.is_deleted == False,
            )
            .all()
        )

    def get_by_teacher_program_semester_subject(
        self, db: Session, teacher_id: UUID, program_id: UUID, semester_id: UUID, subject_id: UUID
    ) -> Optional[TeacherAssignment]:
        return (
            db.query(TeacherAssignment)
            .filter(
                TeacherAssignment.teacher_id == teacher_id,
                TeacherAssignment.program_id == program_id,
                TeacherAssignment.semester_id == semester_id,
                TeacherAssignment.subject_id == subject_id,
                TeacherAssignment.is_deleted == False,
            )
            .first()
        )

    def get_teacher_ids_by_program_semester(
        self, db: Session, program_id: UUID, semester_id: UUID
    ) -> List[UUID]:
        results = (
            db.query(TeacherAssignment.teacher_id)
            .filter(
                TeacherAssignment.program_id == program_id,
                TeacherAssignment.semester_id == semester_id,
                TeacherAssignment.is_deleted == False,
            )
            .all()
        )
        return [r[0] for r in results]

    def get_by_id(self, db: Session, id: UUID) -> Optional[TeacherAssignment]:
        return (
            db.query(TeacherAssignment)
            .options(
                joinedload(TeacherAssignment.teacher),
                joinedload(TeacherAssignment.program),
                joinedload(TeacherAssignment.semester),
                joinedload(TeacherAssignment.subject),
            )
            .filter(TeacherAssignment.id == id, TeacherAssignment.is_deleted == False)
            .first()
        )

    def get_all(self, db: Session, skip: int = 0, limit: int = 100) -> List[TeacherAssignment]:
        return (
            db.query(TeacherAssignment)
            .options(
                joinedload(TeacherAssignment.teacher),
                joinedload(TeacherAssignment.program),
                joinedload(TeacherAssignment.semester),
                joinedload(TeacherAssignment.subject),
            )
            .filter(TeacherAssignment.is_deleted == False)
            .offset(skip)
            .limit(limit)
            .all()
        )

    def add(self, db: Session, entity: TeacherAssignment) -> TeacherAssignment:
        return super().add(db, entity)

    def update(self, db: Session, entity: TeacherAssignment) -> TeacherAssignment:
        return super().update(db, entity)

    def soft_delete(self, db: Session, entity: TeacherAssignment) -> TeacherAssignment:
        return super().soft_delete(db, entity)
