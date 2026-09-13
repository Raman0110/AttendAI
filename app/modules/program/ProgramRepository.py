from typing import Optional, List
from uuid import UUID

from sqlalchemy.orm import Session

from app.core.base_repository import BaseRepository
from app.modules.program.Contracts.IProgramRepository import IProgramRepository
from app.modules.program.Program import Program


class ProgramRepository(BaseRepository[Program], IProgramRepository):

    def __init__(self):
        super().__init__(Program)

    def get_by_code(self, db: Session, code: str) -> Optional[Program]:
        return (
            db.query(Program)
            .filter(Program.code == code, Program.is_deleted == False)
            .first()
        )

    def get_active(self, db: Session) -> List[Program]:
        return (
            db.query(Program)
            .filter(Program.is_active == True, Program.is_deleted == False)
            .all()
        )

    def get_by_id(self, db: Session, id: UUID) -> Optional[Program]:
        return super().get_by_id(db, id)

    def get_all(self, db: Session, skip: int = 0, limit: int = 100, search: Optional[str] = None) -> List[Program]:
        if search:
            return (
                db.query(Program)
                .filter(Program.is_deleted == False, (Program.name.ilike(f"%{search}%") | Program.code.ilike(f"%{search}%")))
                .offset(skip)
                .limit(limit)
                .all()
            )
        return super().get_all(db, skip=skip, limit=limit)

    def count(self, db: Session, search: Optional[str] = None) -> int:
        from sqlalchemy import func
        q = db.query(func.count(Program.id)).filter(Program.is_deleted == False)
        if search:
            q = q.filter((Program.name.ilike(f"%{search}%") | Program.code.ilike(f"%{search}%")))
        return q.scalar() or 0

    def add(self, db: Session, entity: Program) -> Program:
        return super().add(db, entity)

    def update(self, db: Session, entity: Program) -> Program:
        return super().update(db, entity)

    def soft_delete(self, db: Session, entity: Program) -> Program:
        return super().soft_delete(db, entity)
