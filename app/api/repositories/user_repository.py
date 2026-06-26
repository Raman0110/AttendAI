from typing import Optional
from uuid import UUID
from sqlalchemy.orm import Session
from app.core.base_repository import BaseRepository
from app.models.user import User

class UserRepository(BaseRepository[User]):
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

    def get_active_users(self, db: Session) -> list[User]:
        return (
            db.query(User)
            .filter(User.is_active == True, User.is_deleted == False)
            .all()
        )