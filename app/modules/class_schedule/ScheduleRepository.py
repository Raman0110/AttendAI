from typing import List, Optional
from uuid import UUID

from sqlalchemy.orm import Session, joinedload

from app.core.base_repository import BaseRepository
from app.modules.class_schedule.Contracts.IScheduleRepository import IScheduleRepository
from app.modules.class_schedule.ClassScheduleSlot import ClassScheduleSlot


class ScheduleRepository(BaseRepository[ClassScheduleSlot], IScheduleRepository):

    def __init__(self):
        super().__init__(ClassScheduleSlot)

    def _with_joined(self, query):
        return query.options(
            joinedload(ClassScheduleSlot.program),
            joinedload(ClassScheduleSlot.semester),
            joinedload(ClassScheduleSlot.subject),
            joinedload(ClassScheduleSlot.teacher),
        )

    def get_by_id(self, db: Session, id: UUID) -> Optional[ClassScheduleSlot]:
        return (
            self._with_joined(db.query(ClassScheduleSlot))
            .filter(ClassScheduleSlot.id == id, ClassScheduleSlot.is_deleted == False)
            .first()
        )

    def get_by_program_semester(self, db: Session, program_id: UUID, semester_id: UUID) -> List[ClassScheduleSlot]:
        return (
            self._with_joined(db.query(ClassScheduleSlot))
            .filter(
                ClassScheduleSlot.program_id == program_id,
                ClassScheduleSlot.semester_id == semester_id,
                ClassScheduleSlot.is_deleted == False,
            )
            .order_by(ClassScheduleSlot.day_of_week.asc(), ClassScheduleSlot.start_time.asc())
            .all()
        )

    def get_by_teacher(self, db: Session, teacher_id: UUID) -> List[ClassScheduleSlot]:
        return (
            self._with_joined(db.query(ClassScheduleSlot))
            .filter(
                ClassScheduleSlot.teacher_id == teacher_id,
                ClassScheduleSlot.is_deleted == False,
            )
            .order_by(ClassScheduleSlot.day_of_week.asc(), ClassScheduleSlot.start_time.asc())
            .all()
        )

    def find_overlap(
        self, db: Session, program_id: UUID, semester_id: UUID, day_of_week: int,
        start_time, end_time, exclude_id: Optional[UUID] = None,
    ) -> Optional[ClassScheduleSlot]:
        # Overlap iff existing.start < new.end AND existing.end > new.start (adjacent OK)
        q = db.query(ClassScheduleSlot).filter(
            ClassScheduleSlot.program_id == program_id,
            ClassScheduleSlot.semester_id == semester_id,
            ClassScheduleSlot.day_of_week == day_of_week,
            ClassScheduleSlot.start_time < end_time,
            ClassScheduleSlot.end_time > start_time,
            ClassScheduleSlot.is_deleted == False,
        )
        if exclude_id is not None:
            q = q.filter(ClassScheduleSlot.id != exclude_id)
        return q.first()

    def add(self, db: Session, entity: ClassScheduleSlot) -> ClassScheduleSlot:
        return super().add(db, entity)

    def soft_delete(self, db: Session, entity: ClassScheduleSlot) -> ClassScheduleSlot:
        return super().soft_delete(db, entity)
