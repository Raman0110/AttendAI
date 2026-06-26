from typing import Optional

from sqlalchemy.orm import Session

from app.core.base_repository import BaseRepository
from app.models.student import Student


class StudentRepository(BaseRepository[Student]):

    def __init__(self):
        super().__init__(Student)

    def get_by_roll_number(self, db: Session, roll_number: str) -> Optional[Student]:
        return (
            db.query(Student)
            .filter(Student.roll_number == roll_number, Student.is_deleted == False)
            .first()
        )

    def get_by_email(self, db: Session, email: str) -> Optional[Student]:
        return (
            db.query(Student)
            .filter(Student.email == email, Student.is_deleted == False)
            .first()
        )