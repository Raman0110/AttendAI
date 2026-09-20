from abc import ABC, abstractmethod
from typing import List
from uuid import UUID

from sqlalchemy.orm import Session

from app.modules.class_schedule.Dtos.ScheduleSlotRequestDto import ScheduleSlotCreateRequestDto, ScheduleSlotUpdateRequestDto
from app.modules.class_schedule.Dtos.ScheduleSlotResponseDto import ScheduleSlotResponseDto


class IScheduleService(ABC):

    @abstractmethod
    def get_by_program_semester(self, db: Session, program_id: UUID, semester_id: UUID) -> List[ScheduleSlotResponseDto]:
        pass

    @abstractmethod
    def get_my(self, db: Session, user_id: UUID, role: str | None, program_id: UUID | None, semester_id: UUID | None) -> List[ScheduleSlotResponseDto]:
        pass

    @abstractmethod
    def create(self, db: Session, payload: ScheduleSlotCreateRequestDto) -> ScheduleSlotResponseDto:
        pass

    @abstractmethod
    def update(self, db: Session, slot_id: UUID, payload: ScheduleSlotUpdateRequestDto) -> ScheduleSlotResponseDto:
        pass

    @abstractmethod
    def delete(self, db: Session, slot_id: UUID) -> None:
        pass
