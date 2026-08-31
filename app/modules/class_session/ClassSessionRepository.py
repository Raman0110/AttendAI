from typing import Optional, List
from uuid import UUID
from datetime import date

from sqlalchemy.orm import Session
from sqlalchemy import and_

from app.core.base_repository import BaseRepository
from app.modules.class_session.Contracts.IClassSessionRepository import IClassSessionRepository
from app.modules.class_session.ClassSession import ClassSession


class ClassSessionRepository(BaseRepository[ClassSession], IClassSessionRepository):

    def __init__(self):
        super().__init__(ClassSession)

    def get_by_program_semester_date_range(
        self, db: Session, program_id: UUID, semester_id: UUID,
        start_date: date, end_date: date,
    ) -> List[ClassSession]:
        return (
            db.query(ClassSession)
            .filter(
                ClassSession.program_id == program_id,
                ClassSession.semester_id == semester_id,
                ClassSession.date >= start_date,
                ClassSession.date <= end_date,
                ClassSession.is_deleted == False,
            )
            .order_by(ClassSession.date.asc())
            .all()
        )

    def count_by_program_semester_date_range(
        self, db: Session, program_id: UUID, semester_id: UUID,
        start_date: date, end_date: date,
    ) -> int:
        return (
            db.query(ClassSession)
            .filter(
                ClassSession.program_id == program_id,
                ClassSession.semester_id == semester_id,
                ClassSession.date >= start_date,
                ClassSession.date <= end_date,
                ClassSession.is_deleted == False,
            )
            .count()
        )

    def get_active(
        self, db: Session, program_id: UUID, semester_id: UUID, subject_id: UUID, session_date: date,
    ) -> Optional[ClassSession]:
        return (
            db.query(ClassSession)
            .filter(
                ClassSession.program_id == program_id,
                ClassSession.semester_id == semester_id,
                ClassSession.subject_id == subject_id,
                ClassSession.date == session_date,
                ClassSession.ended_at == None,
                ClassSession.is_deleted == False,
            )
            .first()
        )

    def get_by_program_semester_subject_date(
        self, db: Session, program_id: UUID, semester_id: UUID, subject_id: UUID, session_date: date,
    ) -> Optional[ClassSession]:
        return (
            db.query(ClassSession)
            .filter(
                ClassSession.program_id == program_id,
                ClassSession.semester_id == semester_id,
                ClassSession.subject_id == subject_id,
                ClassSession.date == session_date,
                ClassSession.is_deleted == False,
            )
            .first()
        )

    def count_ended_by_program_semester_subject_date_range(
        self, db: Session, program_id: UUID, semester_id: UUID, subject_id: UUID,
        start_date: date, end_date: date,
    ) -> int:
        return (
            db.query(ClassSession)
            .filter(
                ClassSession.program_id == program_id,
                ClassSession.semester_id == semester_id,
                ClassSession.subject_id == subject_id,
                ClassSession.date >= start_date,
                ClassSession.date <= end_date,
                ClassSession.ended_at != None,
                ClassSession.is_deleted == False,
            )
            .count()
        )

    def get_by_id(self, db: Session, id: UUID) -> Optional[ClassSession]:
        return super().get_by_id(db, id)

    def get_all(self, db: Session, skip: int = 0, limit: int = 100) -> List[ClassSession]:
        return super().get_all(db, skip=skip, limit=limit)

    def add(self, db: Session, entity: ClassSession) -> ClassSession:
        return super().add(db, entity)

    def update(self, db: Session, entity: ClassSession) -> ClassSession:
        return super().update(db, entity)

    def soft_delete(self, db: Session, entity: ClassSession) -> ClassSession:
        return super().soft_delete(db, entity)
