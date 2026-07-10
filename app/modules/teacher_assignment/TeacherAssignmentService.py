from typing import List
from uuid import UUID

from sqlalchemy.orm import Session

from app.core.exceptions import ConflictException, NotFoundException
from app.core.unit_of_work import UnitOfWork
from app.modules.teacher_assignment.Contracts.ITeacherAssignmentService import ITeacherAssignmentService
from app.modules.teacher_assignment.Contracts.ITeacherAssignmentRepository import ITeacherAssignmentRepository
from app.modules.teacher_assignment.Dtos.TeacherAssignmentRequestDto import TeacherAssignmentCreateRequestDto
from app.modules.teacher_assignment.Dtos.TeacherAssignmentResponseDto import TeacherAssignmentResponseDto
from app.modules.teacher_assignment.Mappers.TeacherAssignmentMapper import TeacherAssignmentMapper
from app.modules.teacher_assignment.TeacherAssignmentRepository import TeacherAssignmentRepository


class TeacherAssignmentService(ITeacherAssignmentService):

    def __init__(self):
        self._repo: ITeacherAssignmentRepository = TeacherAssignmentRepository()

    def get_by_teacher(self, db: Session, teacher_id: UUID) -> List[TeacherAssignmentResponseDto]:
        assignments = self._repo.get_by_teacher(db, teacher_id)
        return [TeacherAssignmentMapper.to_response(a) for a in assignments]

    def assign(self, db: Session, payload: TeacherAssignmentCreateRequestDto) -> TeacherAssignmentResponseDto:
        existing = self._repo.get_by_teacher_program_semester_subject(
            db, payload.teacher_id, payload.program_id, payload.semester_id, payload.subject_id
        )
        if existing:
            raise ConflictException("Teacher already assigned to this program, semester, and subject")

        assignment = TeacherAssignmentMapper.to_entity(payload)
        with UnitOfWork(db) as uow:
            self._repo.add(db, assignment)
            uow.commit()
        return TeacherAssignmentMapper.to_response(assignment)

    def bulk_assign(
        self, db: Session, teacher_id: UUID, program_semester_subject_ids: list[tuple[UUID, UUID, UUID]]
    ) -> List[TeacherAssignmentResponseDto]:
        results = []
        with UnitOfWork(db) as uow:
            for program_id, semester_id, subject_id in program_semester_subject_ids:
                existing = self._repo.get_by_teacher_program_semester_subject(db, teacher_id, program_id, semester_id, subject_id)
                if existing:
                    continue
                dto = TeacherAssignmentCreateRequestDto(
                    teacher_id=teacher_id, program_id=program_id, semester_id=semester_id, subject_id=subject_id
                )
                assignment = TeacherAssignmentMapper.to_entity(dto)
                self._repo.add(db, assignment)
                results.append(assignment)
            uow.commit()
        return [TeacherAssignmentMapper.to_response(a) for a in results]

    def unassign(self, db: Session, assignment_id: UUID) -> None:
        assignment = self._repo.get_by_id(db, assignment_id)
        if not assignment:
            raise NotFoundException(f"Teacher assignment with id {assignment_id} not found")
        with UnitOfWork(db) as uow:
            self._repo.soft_delete(db, assignment)
            uow.commit()

    def clear_teacher_assignments(self, db: Session, teacher_id: UUID) -> None:
        assignments = self._repo.get_by_teacher(db, teacher_id)
        with UnitOfWork(db) as uow:
            for a in assignments:
                self._repo.soft_delete(db, a)
            uow.commit()
