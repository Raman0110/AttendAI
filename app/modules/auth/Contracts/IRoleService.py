from abc import ABC, abstractmethod
from typing import List
from uuid import UUID

from sqlalchemy.orm import Session

from app.modules.auth.Dtos.RoleResponseDto import RoleResponseDto
from app.modules.auth.Dtos.RoleRequestDto import RoleCreateRequestDto, RoleUpdateRequestDto


class IRoleService(ABC):

    @abstractmethod
    def get_all(self, db: Session) -> List[RoleResponseDto]:
        pass

    @abstractmethod
    def get_by_id(self, db: Session, role_id: UUID) -> RoleResponseDto:
        pass

    @abstractmethod
    def create(self, db: Session, payload: RoleCreateRequestDto) -> RoleResponseDto:
        pass

    @abstractmethod
    def update(self, db: Session, role_id: UUID, payload: RoleUpdateRequestDto) -> RoleResponseDto:
        pass

    @abstractmethod
    def delete(self, db: Session, role_id: UUID) -> None:
        pass
