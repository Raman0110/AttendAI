from uuid import UUID  
from sqlalchemy.orm import Session

from app.api.repositories.student_repository import StudentRepository
from app.core.exceptions import ConflictException, NotFoundException
from app.core.unit_of_work import UnitOfWork
from app.models.student import Student
from app.shared.schemas.student_schema import StudentCreate, StudentUpdate


class StudentService:

    def __init__(self):
        self._repo = StudentRepository()

    def get_all(self, db: Session, skip: int = 0, limit: int = 100) -> list[Student]:
        return self._repo.get_all(db, skip=skip, limit=limit)

    def get_by_id(self, db: Session, student_id: UUID) -> Student:  
        student = self._repo.get_by_id(db, student_id)
        if not student:
            raise NotFoundException(f"Student with id {student_id} not found")
        return student

    def create(self, db: Session, payload: StudentCreate) -> Student:
        if self._repo.get_by_roll_number(db, payload.roll_number):
            raise ConflictException(f"Roll number '{payload.roll_number}' already exists")

        if payload.email and self._repo.get_by_email(db, payload.email):
            raise ConflictException(f"Email '{payload.email}' already exists")

        student = Student(
            roll_number=payload.roll_number,
            full_name=payload.full_name,
            class_name=payload.class_name,
            email=payload.email,
        )

        with UnitOfWork(db) as uow:
            self._repo.add(db, student)
            uow.commit()

        return student

    def update(self, db: Session, student_id: UUID, payload: StudentUpdate) -> Student:  
        student = self.get_by_id(db, student_id)

        if payload.full_name is not None:
            student.full_name = payload.full_name
        if payload.class_name is not None:
            student.class_name = payload.class_name
        if payload.email is not None:
            if self._repo.get_by_email(db, payload.email):
                raise ConflictException(f"Email '{payload.email}' already exists")
            student.email = payload.email

        with UnitOfWork(db) as uow:
            self._repo.update(db, student)
            uow.commit()

        return student

    def delete(self, db: Session, student_id: UUID) -> None:  
        student = self.get_by_id(db, student_id)
        with UnitOfWork(db) as uow:
            self._repo.soft_delete(db, student)
            uow.commit()