from abc import ABC, abstractmethod
from typing import List, Optional
from uuid import UUID

from sqlalchemy.orm import Session

from app.modules.class_schedule.ClassScheduleSlot import ClassScheduleSlot


class IScheduleRepository(ABC):

    @abstractmethod
    def get_by_id(self, db: Session, id: UUID) -> Optional[ClassScheduleSlot]:
        pass

    @abstractmethod
    def get_by_program_semester(self, db: Session, program_id: UUID, semester_id: UUID) -> List[ClassScheduleSlot]:
        pass

    @abstractmethod
    def get_by_teacher(self, db: Session, teacher_id: UUID) -> List[ClassScheduleSlot]:
        pass

    @abstractmethod
    def find_overlap(
        self, db: Session, program_id: UUID, semester_id: UUID, day_of_week: int,
        start_time, end_time, exclude_id: Optional[UUID] = None,
    ) -> Optional[ClassScheduleSlot]:
        pass

    @abstractmethod
    def add(self, db: Session, entity: ClassScheduleSlot) -> ClassScheduleSlot:
        pass

    @abstractmethod
    def soft_delete(self, db: Session, entity: ClassScheduleSlot) -> ClassScheduleSlot:
        pass
