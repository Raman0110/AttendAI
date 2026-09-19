from datetime import datetime, timedelta, timezone
from uuid import UUID
from typing import Optional

import bcrypt
from jose import JWTError, jwt

from app.core.config import get_settings
from app.core.exceptions import UnauthorizedException
from app.modules.auth.Dtos.AuthResponseDto import TokenData

settings = get_settings()


def generate_salt() -> str:
    """Generate a random bcrypt salt string (e.g. `$2b$12$<22-char-salt>`) for explicit per-user salting."""
    return bcrypt.gensalt(rounds=settings.PASSWORD_HASH_ROUNDS).decode("utf-8")


def hash_password(password: str, salt: Optional[str] = None) -> str:
    """Hash a password with an explicit per-user salt (auto-generated when not provided)."""
    salt_value = salt if salt else generate_salt()
    return bcrypt.hashpw(password.encode("utf-8"), salt_value.encode("utf-8")).decode("utf-8")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    try:
        return bcrypt.checkpw(plain_password.encode("utf-8"), hashed_password.encode("utf-8"))
    except (ValueError, TypeError):
        return False


def create_access_token(user_id: UUID, username: str, role: str) -> str:
    expire = datetime.now(timezone.utc) + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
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
