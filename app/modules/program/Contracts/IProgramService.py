from abc import ABC, abstractmethod
from typing import List
from uuid import UUID

from sqlalchemy.orm import Session

from app.modules.program.Dtos.ProgramResponseDto import ProgramResponseDto
from app.modules.program.Dtos.ProgramRequestDto import ProgramCreateRequestDto, ProgramUpdateRequestDto


class IProgramService(ABC):

    @abstractmethod
    def get_all(self, db: Session) -> List[ProgramResponseDto]:
        pass

    @abstractmethod
    def get_active(self, db: Session) -> List[ProgramResponseDto]:
        pass

    @abstractmethod
    def get_by_id(self, db: Session, program_id: UUID) -> ProgramResponseDto:
        pass

    @abstractmethod
    def create(self, db: Session, payload: ProgramCreateRequestDto) -> ProgramResponseDto:
        pass

    @abstractmethod
    def update(self, db: Session, program_id: UUID, payload: ProgramUpdateRequestDto) -> ProgramResponseDto:
        pass

    @abstractmethod
    def delete(self, db: Session, program_id: UUID) -> None:
        pass
