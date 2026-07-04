from typing import Optional, List
from uuid import UUID

from sqlalchemy.orm import Session

from app.core.base_repository import BaseRepository
from app.modules.semester.Contracts.ISemesterRepository import ISemesterRepository
from app.modules.semester.Semester import Semester


class SemesterRepository(BaseRepository[Semester], ISemesterRepository):

    def __init__(self):
        super().__init__(Semester)

    def get_by_code(self, db: Session, code: str) -> Optional[Semester]:
        return (
            db.query(Semester)
            .filter(Semester.code == code, Semester.is_deleted == False)
            .first()
        )

    def get_active(self, db: Session) -> List[Semester]:
        return (
            db.query(Semester)
            .filter(Semester.is_active == True, Semester.is_deleted == False)
            .all()
        )

    def get_by_id(self, db: Session, id: UUID) -> Optional[Semester]:
        return super().get_by_id(db, id)

    def get_all(self, db: Session, skip: int = 0, limit: int = 100) -> List[Semester]:
        return super().get_all(db, skip=skip, limit=limit)

    def add(self, db: Session, entity: Semester) -> Semester:
        return super().add(db, entity)

    def update(self, db: Session, entity: Semester) -> Semester:
        return super().update(db, entity)

    def soft_delete(self, db: Session, entity: Semester) -> Semester:
        return super().soft_delete(db, entity)
