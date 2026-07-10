from abc import ABC, abstractmethod
from typing import List, Optional
from uuid import UUID

from sqlalchemy.orm import Session

from app.modules.teacher_assignment.TeacherAssignment import TeacherAssignment


class ITeacherAssignmentRepository(ABC):

    @abstractmethod
    def get_by_id(self, db: Session, id: UUID) -> Optional[TeacherAssignment]:
        pass

    @abstractmethod
    def get_by_teacher(self, db: Session, teacher_id: UUID) -> List[TeacherAssignment]:
        pass

    @abstractmethod
    def get_all(self, db: Session, skip: int = 0, limit: int = 100) -> List[TeacherAssignment]:
        pass

    @abstractmethod
    def add(self, db: Session, entity: TeacherAssignment) -> TeacherAssignment:
        pass

    @abstractmethod
    def update(self, db: Session, entity: TeacherAssignment) -> TeacherAssignment:
        pass

    @abstractmethod
    def soft_delete(self, db: Session, entity: TeacherAssignment) -> TeacherAssignment:
        pass

    @abstractmethod
    def get_by_teacher_program_semester_subject(self, db: Session, teacher_id: UUID, program_id: UUID, semester_id: UUID, subject_id: UUID) -> Optional[TeacherAssignment]:
        pass
