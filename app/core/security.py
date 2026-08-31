from datetime import datetime, timedelta
from uuid import UUID
from typing import Optional

from passlib.context import CryptContext
from jose import JWTError, jwt

from app.core.config import get_settings
from app.core.exceptions import UnauthorizedException
from app.modules.auth.Dtos.AuthResponseDto import TokenData

settings = get_settings()
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def hash_password(password: str) -> str:
    return pwd_context.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)


def create_access_token(user_id: UUID, username: str, role: str) -> str:
    expire = datetime.utcnow() + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode = {
        "sub": str(user_id),
        "username": username,
        "role": role,
        "exp": expire,
    }
    return jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)


def decode_token(token: str) -> TokenData:
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        user_id = payload.get("sub")
        username = payload.get("username")
        role = payload.get("role")
        if not user_id or not username or not role:
            raise UnauthorizedException("Invalid token")
        return TokenData(user_id=UUID(str(user_id)), username=str(username), role=str(role))
    except JWTError:
        raise UnauthorizedException("Could not validate credentials")
