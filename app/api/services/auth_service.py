from uuid import UUID
from datetime import datetime, timedelta
from typing import Optional
from sqlalchemy.orm import Session
from passlib.context import CryptContext
from jose import JWTError, jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.core.database import get_db

from app.api.repositories.user_repository import UserRepository
from app.api.repositories.role_repository import RoleRepository
from app.core.config import get_settings
from app.core.exceptions import NotFoundException, ConflictException, UnauthorizedException
from app.core.unit_of_work import UnitOfWork
from app.models.user import User
from app.models.role import Role
from app.models.user_role import UserRole
from app.shared.schemas.auth_schema import UserCreate, UserUpdate, TokenData, StudentRegister

settings = get_settings()

DEFAULT_ROLE_NAME = "student"

# Password hashing context
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# Bearer token scheme
bearer_scheme = HTTPBearer()

class AuthService:
    def __init__(self):
        self._user_repo = UserRepository()
        self._role_repo = RoleRepository()
        self._settings = settings

    def resolve_role(self, db: Session, role_name: Optional[str]) -> Role:
        """Look up a role by name in the roles table. Falls back to the default role if none given."""
        name = (role_name or DEFAULT_ROLE_NAME).strip().lower()
        role = self._role_repo.get_by_name(db, name)
        if not role:
            raise NotFoundException(f"Role '{name}' not found")
        return role

    def assign_role(self, db: Session, user: User, role: Role) -> None:
        """Link a user to a role via the user_role table."""
        db.add(UserRole(user_id=user.id, role_id=role.id))
        db.flush()

    def replace_role(self, db: Session, user: User, role: Role) -> None:
        """Soft-delete the user's current role link(s) and assign a new one."""
        existing_links = (
            db.query(UserRole)
            .filter(UserRole.user_id == user.id, UserRole.is_deleted == False)
            .all()
        )
        for link in existing_links:
            link.is_deleted = True
        self.assign_role(db, user, role)
        db.expire(user, ["roles"])

    def hash_password(self, password: str) -> str:
        """Hash a password."""
        return pwd_context.hash(password)

    def verify_password(self, plain_password: str, hashed_password: str) -> bool:
        """Verify a password against its hash."""
        return pwd_context.verify(plain_password, hashed_password)

    def create_access_token(self, user: User) -> str:
        """Create JWT access token."""
        expire = datetime.utcnow() + timedelta(minutes=self._settings.ACCESS_TOKEN_EXPIRE_MINUTES)
        to_encode = {
            "sub": str(user.id),
            "username": user.username,
            "role": user.role,
            "exp": expire
        }
        return jwt.encode(to_encode, self._settings.SECRET_KEY, algorithm=self._settings.ALGORITHM)

    def decode_token(self, token: str) -> TokenData:
        """Decode JWT token."""
        try:
            payload = jwt.decode(token, self._settings.SECRET_KEY, algorithms=[self._settings.ALGORITHM])
            user_id = payload.get("sub")
            username = payload.get("username")
            role = payload.get("role")
            if not user_id or not username:
                raise UnauthorizedException("Invalid token")
            return TokenData(user_id=UUID(user_id), username=username, role=role)
        except JWTError:
            raise UnauthorizedException("Could not validate credentials")

    async def get_current_user(
        self, db: Session, token: str
    ) -> User:
        """Get current user from token."""
        token_data = self.decode_token(token)
        user = self._user_repo.get_by_id(db, token_data.user_id)
        if not user:
            raise UnauthorizedException("User not found")
        if not user.is_active:
            raise UnauthorizedException("User is inactive")
        return user

    async def get_current_active_user(
        self, db: Session, current_user: User = Depends(get_current_user)
    ) -> User:
        """Get current active user."""
        if not current_user.is_active:
            raise UnauthorizedException("User is inactive")
        return current_user

    async def get_current_superuser(
        self, db: Session, current_user: User = Depends(get_current_user)
    ) -> User:
        """Get current superuser."""
        if not current_user.is_superuser:
            raise UnauthorizedException("Not enough permissions")
        return current_user

    def register(self, db: Session, payload: UserCreate) -> User:
        """Register a new user."""
        # Check if username exists
        if self._user_repo.get_by_username(db, payload.username):
            raise ConflictException(f"Username '{payload.username}' already exists")

        # Check if email exists
        if self._user_repo.get_by_email(db, payload.email):
            raise ConflictException(f"Email '{payload.email}' already exists")

        role = self.resolve_role(db, payload.role)

        user = User(
            username=payload.username,
            email=payload.email,
            full_name=payload.full_name,
            password_hash=self.hash_password(payload.password),
            is_active=True
        )

        with UnitOfWork(db) as uow:
            self._user_repo.add(db, user)
            self.assign_role(db, user, role)
            uow.commit()

        return user

    def login(self, db: Session, username: str, password: str) -> dict:
        """Login user."""
        user = self._user_repo.get_by_username(db, username)
        if not user:
            raise UnauthorizedException("Invalid username or password")
        
        if not user.is_active:
            raise UnauthorizedException("User is inactive")
        
        if not self.verify_password(password, user.password_hash):
            raise UnauthorizedException("Invalid username or password")

        # Create access token
        access_token = self.create_access_token(user)
        
        return {
            "access_token": access_token,
            "token_type": "bearer",
            "expires_in": self._settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60
        }

    def change_password(
        self, db: Session, user_id: UUID, current_password: str, new_password: str
    ) -> bool:
        """Change user password."""
        user = self._user_repo.get_by_id(db, user_id)
        if not user:
            raise NotFoundException("User not found")
        
        if not self.verify_password(current_password, user.password_hash):
            raise UnauthorizedException("Current password is incorrect")
        
        user.password_hash = self.hash_password(new_password)
        
        with UnitOfWork(db) as uow:
            self._user_repo.update(db, user)
            uow.commit()
        
        return True

    def student_register(self, db: Session, payload: StudentRegister) -> User:
        """Register a new student."""
        # Check if email already exists
        if self._user_repo.get_by_email(db, payload.email):
            raise ConflictException(f"Email '{payload.email}' already exists")
        
        # Generate username from email (remove domain part and make unique if needed)
        base_username = payload.email.split("@")[0].lower()
        username = base_username
        counter = 1
        
        # Ensure username is unique
        while self._user_repo.get_by_username(db, username):
            username = f"{base_username}{counter}"
            counter += 1

        role = self.resolve_role(db, DEFAULT_ROLE_NAME)

        # Create new student user
        user = User(
            username=username,
            email=payload.email,
            full_name=payload.full_name,
            password_hash=self.hash_password(payload.password),
            semester_id=payload.semester_id,
            program_id=payload.program_id,
            is_active=True
        )

        with UnitOfWork(db) as uow:
            self._user_repo.add(db, user)
            self.assign_role(db, user, role)
            uow.commit()

        return user

    def student_login(self, db: Session, email: str, password: str) -> dict:
        """Login student by email."""
        user = self._user_repo.get_by_email(db, email)
        if not user:
            raise UnauthorizedException("Invalid email or password")
        
        if user.role != DEFAULT_ROLE_NAME:
            raise UnauthorizedException("This endpoint is for students only")
        
        if not user.is_active:
            raise UnauthorizedException("User is inactive")
        
        if not self.verify_password(password, user.password_hash):
            raise UnauthorizedException("Invalid email or password")

        # Create access token
        access_token = self.create_access_token(user)
        
        return {
            "access_token": access_token,
            "token_type": "bearer",
            "expires_in": self._settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60
        }

async def get_current_user_dependency(
    db: Session = Depends(get_db),
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme)
):
    auth_service = AuthService()
    return await auth_service.get_current_user(db, credentials.credentials)

# Dependency to get current active user
async def get_current_active_user_dependency(
    current_user: User = Depends(get_current_user_dependency)
):
    return current_user

async def get_current_superuser_dependency(
    current_user: User = Depends(get_current_user_dependency)
):
    if not current_user.is_superuser:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not enough permissions"
        )
    return current_user