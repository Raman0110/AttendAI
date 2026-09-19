from typing import Optional, List
from uuid import UUID

from sqlalchemy.orm import Session

from app.core.base_repository import BaseRepository
from app.modules.auth.Contracts.IAuthRepository import IAuthRepository
from app.modules.auth.User import User


class AuthRepository(BaseRepository[User], IAuthRepository):

    def __init__(self):
        super().__init__(User)

    def get_by_username(self, db: Session, username: str) -> Optional[User]:
        return (
            db.query(User)
            .filter(User.username == username, User.is_deleted == False)
            .first()
        )

    def get_by_email(self, db: Session, email: str) -> Optional[User]:
        return (
            db.query(User)
            .filter(User.email == email, User.is_deleted == False)
            .first()
        )

    def get_by_phone_number(self, db: Session, phone_number: str) -> Optional[User]:
        """Active-only phone lookup. Deleted = gone, reuse allowed via partial index."""
        phone = (phone_number or "").strip()
        if not phone:
            return None
        return (
            db.query(User)
            .filter(User.phone_number == phone, User.is_deleted == False)
            .first()
        )

    def get_active_users(self, db: Session) -> List[User]:
        return (
            db.query(User)
            .filter(User.is_active == True, User.is_deleted == False)
            .all()
        )

    def get_by_id(self, db: Session, id: UUID) -> Optional[User]:
        return super().get_by_id(db, id)

    def get_all(self, db: Session, skip: int = 0, limit: int = 100, search: Optional[str] = None) -> List[User]:
        if search:
            return (
                db.query(User)
                .filter(User.is_deleted == False, (User.username.ilike(f"%{search}%") | User.email.ilike(f"%{search}%") | User.full_name.ilike(f"%{search}%")))
                .offset(skip)
                .limit(limit)
                .all()
            )
        return super().get_all(db, skip=skip, limit=limit)

    def count(self, db: Session, search: Optional[str] = None) -> int:
        from sqlalchemy import func
        q = db.query(func.count(User.id)).filter(User.is_deleted == False)
        if search:
            q = q.filter((User.username.ilike(f"%{search}%") | User.email.ilike(f"%{search}%") | User.full_name.ilike(f"%{search}%")))
        return q.scalar() or 0

    def add(self, db: Session, entity: User) -> User:
        return super().add(db, entity)

    def update(self, db: Session, entity: User) -> User:
        return super().update(db, entity)

    def soft_delete(self, db: Session, entity: User) -> User:
        return super().soft_delete(db, entity)

    def get_by_program_semester(self, db: Session, program_id: UUID, semester_id: UUID) -> List[User]:
        return (
            db.query(User)
            .filter(
                User.program_id == program_id,
                User.semester_id == semester_id,
                User.is_deleted == False,
            )
            .all()
        )

    def get_by_program(self, db: Session, program_id: UUID) -> List[User]:
        return (
            db.query(User)
            .filter(
                User.program_id == program_id,
                User.is_deleted == False,
            )
            .all()
        )

    def get_users_by_ids(self, db: Session, ids: List[UUID]) -> List[User]:
        return (
            db.query(User)
            .filter(
                User.id.in_(ids),
                User.is_deleted == False,
            )
            .all()
        )
