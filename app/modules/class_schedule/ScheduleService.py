from typing import List
from uuid import UUID

from sqlalchemy.orm import Session

from app.core.exceptions import BadRequestException, NotFoundException
from app.core.unit_of_work import UnitOfWork
from app.modules.class_schedule.Contracts.IScheduleService import IScheduleService
from app.modules.class_schedule.Contracts.IScheduleRepository import IScheduleRepository
from app.modules.class_schedule.Dtos.ScheduleSlotRequestDto import ScheduleSlotCreateRequestDto, ScheduleSlotUpdateRequestDto
from app.modules.class_schedule.Dtos.ScheduleSlotResponseDto import ScheduleSlotResponseDto
from app.modules.class_schedule.Mappers.ScheduleSlotMapper import ScheduleSlotMapper
from app.modules.class_schedule.ScheduleRepository import ScheduleRepository


class ScheduleService(IScheduleService):

    def __init__(self):
        self._repo: IScheduleRepository = ScheduleRepository()

    def _assert_curriculum_and_teacher(
        self, db: Session, program_id: UUID, semester_id: UUID, subject_id: UUID, teacher_id: UUID
    ) -> None:
        from app.modules.program_semester_subject.ProgramSemesterSubjectRepository import ProgramSemesterSubjectRepository
        from app.modules.teacher_assignment.TeacherAssignmentRepository import TeacherAssignmentRepository

        mapping = ProgramSemesterSubjectRepository().get_by_triple(db, program_id, semester_id, subject_id)
        if not mapping:
            raise BadRequestException("Subject is not part of this program and semester. Map it in the program curriculum first.")
        assignment = TeacherAssignmentRepository().get_by_teacher_program_semester_subject(
            db, teacher_id, program_id, semester_id, subject_id
        )
        if not assignment:
            raise BadRequestException("Teacher is not assigned to this program, semester, and subject.")

    def _assert_no_overlap(
        self, db: Session, program_id: UUID, semester_id: UUID, day_of_week: int,
        start_time, end_time, exclude_id=None,
    ) -> None:
        if start_time >= end_time:
            raise BadRequestException("start_time must be before end_time")
        clash = self._repo.find_overlap(db, program_id, semester_id, day_of_week, start_time, end_time, exclude_id)
        if clash:
            raise BadRequestException("Time overlaps another class for this program, semester, and day")

    def get_by_program_semester(self, db: Session, program_id: UUID, semester_id: UUID) -> List[ScheduleSlotResponseDto]:
        rows = self._repo.get_by_program_semester(db, program_id, semester_id)
        return [ScheduleSlotMapper.to_response(r) for r in rows]

    def get_my(self, db: Session, user_id: UUID, role: str | None, program_id: UUID | None, semester_id: UUID | None) -> List[ScheduleSlotResponseDto]:
        if (role or "").lower() == "teacher":
            rows = self._repo.get_by_teacher(db, user_id)
        else:
            if not program_id or not semester_id:
                raise BadRequestException("Student is not enrolled in a program and semester")
            rows = self._repo.get_by_program_semester(db, program_id, semester_id)
        return [ScheduleSlotMapper.to_response(r) for r in rows]

    def create(self, db: Session, payload: ScheduleSlotCreateRequestDto) -> ScheduleSlotResponseDto:
        self._assert_curriculum_and_teacher(db, payload.program_id, payload.semester_id, payload.subject_id, payload.teacher_id)
        self._assert_no_overlap(db, payload.program_id, payload.semester_id, payload.day_of_week, payload.start_time, payload.end_time)
        slot = ScheduleSlotMapper.to_entity(payload)
        with UnitOfWork(db) as uow:
            self._repo.add(db, slot)
            uow.commit()
        return ScheduleSlotMapper.to_response(slot)

    def update(self, db: Session, slot_id: UUID, payload: ScheduleSlotUpdateRequestDto) -> ScheduleSlotResponseDto:
        slot = self._repo.get_by_id(db, slot_id)
        if not slot:
            raise NotFoundException(f"Schedule slot with id {slot_id} not found")
        slot = ScheduleSlotMapper.to_updated_entity(slot, payload)
        self._assert_curriculum_and_teacher(db, slot.program_id, slot.semester_id, slot.subject_id, slot.teacher_id)
        self._assert_no_overlap(db, slot.program_id, slot.semester_id, slot.day_of_week, slot.start_time, slot.end_time, exclude_id=slot.id)
        with UnitOfWork(db) as uow:
            self._repo.update(db, slot)
            uow.commit()
        return ScheduleSlotMapper.to_response(slot)

    def delete(self, db: Session, slot_id: UUID) -> None:
        slot = self._repo.get_by_id(db, slot_id)
        if not slot:
            raise NotFoundException(f"Schedule slot with id {slot_id} not found")
        with UnitOfWork(db) as uow:
            self._repo.soft_delete(db, slot)
            uow.commit()
