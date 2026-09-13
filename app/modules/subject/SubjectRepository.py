from typing import Optional
from uuid import UUID

from sqlalchemy.orm import Session

from app.core.base_repository import BaseRepository
from app.modules.subject.Contracts.ISubjectRepository import ISubjectRepository
from app.modules.subject.Subject import Subject


class SubjectRepository(BaseRepository[Subject], ISubjectRepository):

    def __init__(self):
        super().__init__(Subject)

    def get_by_code(self, db: Session, code: str) -> Optional[Subject]:
        return (
            db.query(Subject)
            .filter(Subject.code == code, Subject.is_deleted == False)
            .first()
        )

    def get_by_id(self, db: Session, id: UUID) -> Optional[Subject]:
        return super().get_by_id(db, id)

    def get_all(self, db: Session, skip: int = 0, limit: int = 100, search: Optional[str] = None):
        if search:
            return (
                db.query(Subject)
                .filter(Subject.is_deleted == False, (Subject.name.ilike(f"%{search}%") | Subject.code.ilike(f"%{search}%")))
                .offset(skip)
                .limit(limit)
                .all()
            )
        return super().get_all(db, skip=skip, limit=limit)

    def count(self, db: Session, search: Optional[str] = None) -> int:
        from sqlalchemy import func
        q = db.query(func.count(Subject.id)).filter(Subject.is_deleted == False)
        if search:
            q = q.filter((Subject.name.ilike(f"%{search}%") | Subject.code.ilike(f"%{search}%")))
        return q.scalar() or 0

    def add(self, db: Session, entity: Subject) -> Subject:
        return super().add(db, entity)

    def update(self, db: Session, entity: Subject) -> Subject:
        return super().update(db, entity)

    def soft_delete(self, db: Session, entity: Subject) -> Subject:
        return super().soft_delete(db, entity)
