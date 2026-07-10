from abc import ABC, abstractmethod
from typing import List
from uuid import UUID

from sqlalchemy.orm import Session

from app.modules.teacher_assignment.Dtos.TeacherAssignmentRequestDto import TeacherAssignmentCreateRequestDto
from app.modules.teacher_assignment.Dtos.TeacherAssignmentResponseDto import TeacherAssignmentResponseDto


class ITeacherAssignmentService(ABC):

    @abstractmethod
    def get_by_teacher(self, db: Session, teacher_id: UUID) -> List[TeacherAssignmentResponseDto]:
        pass

    @abstractmethod
    def assign(self, db: Session, payload: TeacherAssignmentCreateRequestDto) -> TeacherAssignmentResponseDto:
        pass

    @abstractmethod
    def bulk_assign(self, db: Session, teacher_id: UUID, program_semester_subject_ids: list[tuple[UUID, UUID, UUID]]) -> List[TeacherAssignmentResponseDto]:
        pass

    @abstractmethod
    def unassign(self, db: Session, assignment_id: UUID) -> None:
        pass

    @abstractmethod
    def clear_teacher_assignments(self, db: Session, teacher_id: UUID) -> None:
        pass
