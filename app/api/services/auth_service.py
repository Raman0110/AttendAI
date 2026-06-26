from uuid import UUID
from datetime import datetime, timedelta
from typing import Optional
from sqlalchemy.orm import Session
from passlib.context import CryptContext
from jose import JWTError, jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer

from app.core.database import get_db

from app.api.repositories.user_repository import UserRepository
from app.core.config import get_settings
from app.core.exceptions import NotFoundException, ConflictException, UnauthorizedException
from app.core.unit_of_work import UnitOfWork
from app.models.user import User
from app.shared.schemas.auth_schema import UserCreate, UserUpdate, TokenData

settings = get_settings()

# Password hashing context
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# OAuth2 scheme
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")

class AuthService:
    def __init__(self):
        self._user_repo = UserRepository()
        self._settings = settings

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
        self, db: Session, token: str = Depends(oauth2_scheme)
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

        user = User(
            username=payload.username,
            email=payload.email,
            full_name=payload.full_name,
            password_hash=self.hash_password(payload.password),
            role=payload.role,
            is_active=True
        )

        with UnitOfWork(db) as uow:
            self._user_repo.add(db, user)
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

async def get_current_user_dependency(
    db: Session = Depends(get_db),
    token: str = Depends(oauth2_scheme)
):
    auth_service = AuthService()
    return await auth_service.get_current_user(db, token)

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