from abc import ABC, abstractmethod
from typing import Optional
from uuid import UUID

from sqlalchemy.orm import Session

from app.modules.auth.Dtos.AuthRequestDto import UserCreateRequestDto, UserLoginRequestDto, ChangePasswordRequestDto
from app.modules.auth.Dtos.AuthResponseDto import UserResponseDto, TokenResponseDto


class IAuthService(ABC):

    @abstractmethod
    def register(self, db: Session, payload: UserCreateRequestDto) -> UserResponseDto:
        pass

    @abstractmethod
    def login(self, db: Session, payload: UserLoginRequestDto) -> TokenResponseDto:
        pass

    @abstractmethod
    def change_password(self, db: Session, user_id: UUID, payload: ChangePasswordRequestDto) -> bool:
        pass
