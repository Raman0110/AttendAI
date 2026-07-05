from typing import Optional
from uuid import UUID

from sqlalchemy.orm import Session

from app.core.exceptions import NotFoundException, ConflictException, UnauthorizedException
from app.core.security import hash_password, verify_password, create_access_token, decode_token
from app.core.unit_of_work import UnitOfWork
from app.modules.auth.Contracts.IAuthService import IAuthService
from app.modules.auth.Contracts.IAuthRepository import IAuthRepository
from app.modules.auth.Dtos.AuthRequestDto import (
    UserCreateRequestDto,
    UserLoginRequestDto,
    ChangePasswordRequestDto,
    UserUpdateRequestDto,
)
from app.modules.auth.Dtos.AuthResponseDto import UserResponseDto, TokenResponseDto
from app.modules.auth.Mappers.AuthMapper import AuthMapper
from app.modules.auth.AuthRepository import AuthRepository
from app.modules.auth.RoleRepository import RoleRepository
from app.modules.auth.User import User
from app.modules.auth.Role import Role
from app.modules.auth.UserRole import UserRole

DEFAULT_ROLE_NAME = "student"


class AuthService(IAuthService):

    def __init__(self):
        self._repo: IAuthRepository = AuthRepository()
        self._role_repo = RoleRepository()

    def get_current_user(self, db: Session, token: str) -> User:
        token_data = decode_token(token)
        user = self._repo.get_by_id(db, token_data.user_id)
        if not user or user.is_deleted:
            raise UnauthorizedException("User not found or inactive")
        return user

    def resolve_role(self, db: Session, role_name: Optional[str]) -> Role:
        name = (role_name or DEFAULT_ROLE_NAME).strip().lower()
        role = self._role_repo.get_by_name(db, name)
        if not role:
            raise NotFoundException(f"Role '{name}' not found")
        return role

    def assign_role(self, db: Session, user: User, role: Role) -> None:
        db.add(UserRole(user_id=user.id, role_id=role.id))
        db.flush()

    def replace_role(self, db: Session, user: User, role: Role) -> None:
        existing_links = (
            db.query(UserRole)
            .filter(UserRole.user_id == user.id, UserRole.is_deleted == False)
            .all()
        )
        for link in existing_links:
            link.is_deleted = True
        self.assign_role(db, user, role)
        db.expire(user, ["roles"])

    def register(self, db: Session, payload: UserCreateRequestDto) -> UserResponseDto:
        if self._repo.get_by_username(db, payload.username):
            raise ConflictException(f"Username '{payload.username}' already exists")

        if self._repo.get_by_email(db, str(payload.email)):
            raise ConflictException(f"Email '{payload.email}' already exists")

        role = self.resolve_role(db, payload.role)

        user = User(
            username=payload.username,
            email=str(payload.email),
            full_name=payload.full_name,
            password_hash=hash_password(payload.password),
            is_active=True,
            program_id=payload.program_id,
            semester_id=payload.semester_id,
        )

        with UnitOfWork(db) as uow:
            self._repo.add(db, user)
            self.assign_role(db, user, role)
            uow.commit()

        return AuthMapper.to_user_response(user)

    def login(self, db: Session, payload: UserLoginRequestDto) -> TokenResponseDto:
        user = self._repo.get_by_username(db, payload.username)
        if not user:
            raise UnauthorizedException("Invalid username or password")

        if not user.is_active:
            raise UnauthorizedException("User is inactive")

        if not verify_password(payload.password, user.password_hash):
            raise UnauthorizedException("Invalid username or password")

        access_token = create_access_token(user.id, user.username, user.role)
        return TokenResponseDto(
            access_token=access_token,
            expires_in=1800,
        )

    def change_password(self, db: Session, user_id: UUID, payload: ChangePasswordRequestDto) -> bool:
        user = self._repo.get_by_id(db, user_id)
        if not user:
            raise NotFoundException("User not found")

        if not verify_password(payload.current_password, user.password_hash):
            raise UnauthorizedException("Current password is incorrect")

        user.password_hash = hash_password(payload.new_password)
        with UnitOfWork(db) as uow:
            self._repo.update(db, user)
            uow.commit()
        return True
