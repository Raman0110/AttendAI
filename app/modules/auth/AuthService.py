import logging
from typing import Optional
from uuid import UUID

from sqlalchemy.orm import Session

from app.core.exceptions import NotFoundException, ConflictException, UnauthorizedException
from app.core.security import hash_password, verify_password, create_access_token, decode_token, generate_salt
from app.core.unit_of_work import UnitOfWork
from app.modules.auth.Contracts.IAuthService import IAuthService
from app.modules.auth.Contracts.IAuthRepository import IAuthRepository
from app.modules.auth.Dtos.AuthRequestDto import (
    UserCreateRequestDto,
    UserLoginRequestDto,
    FaceLoginRequestDto,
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

logger = logging.getLogger(__name__)

DEFAULT_ROLE_NAME = "student"

# In-memory rate limit for face login: ip -> (count, window_start)
_face_login_attempts: dict[str, list] = {}
_FACE_LOGIN_MAX_ATTEMPTS = 5
_FACE_LOGIN_WINDOW_SEC = 60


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
        # Deleted = gone: only active rows block. Partial unique indexes allow
        # fresh INSERT reusing username/email/phone of a soft-deleted row.
        if self._repo.get_by_username(db, payload.username):
            raise ConflictException(f"Username '{payload.username}' already exists")

        if self._repo.get_by_email(db, str(payload.email)):
            raise ConflictException(f"Email '{payload.email}' already exists")

        phone = (payload.phone_number or "").strip() or None
        if phone and self._repo.get_by_phone_number(db, phone):
            raise ConflictException("Phone number already exists")

        role = self.resolve_role(db, payload.role)

        salt = generate_salt()
        user = User(
            username=payload.username,
            email=str(payload.email),
            full_name=payload.full_name,
            password_hash=hash_password(payload.password, salt),
            password_salt=salt,
            is_active=True,
            program_id=payload.program_id,
            semester_id=payload.semester_id,
            phone_number=phone,
            parent_number=payload.parent_number,
            parent_email=str(payload.parent_email) if payload.parent_email else None,
        )

        with UnitOfWork(db) as uow:
            self._repo.add(db, user)
            self.assign_role(db, user, role)
            uow.commit()

        # Pure async welcome email: queued for the worker, never blocks registration.
        try:
            self._queue_welcome_email(db, user, payload.password)
        except Exception as ex:
            logger.error(f"[register] welcome email queue failed for {user.username}: {ex}")

        return AuthMapper.to_user_response(user)

    def _queue_welcome_email(self, db: Session, user: User, plain_password: str) -> None:
        from app.modules.email_template.EmailTemplateService import EmailTemplateService
        from app.modules.email_template.EmailTasks import send_email_background

        email = getattr(user, "email", None)
        if not email:
            return
        context = {
            "full_name": user.full_name or user.username,
            "username": user.username,
            "email": email,
            "password": plain_password,
            "institution": "AttendAI",
        }
        fallback_subject = f"Welcome to AttendAI, {user.full_name or user.username}"
        fallback_body = (
            "Dear {full_name},\n\n"
            "Your account has been created on AttendAI.\n\n"
            "Username: {username}\nEmail: {email}\nPassword: {password}\n\n"
            "Please log in and consider changing your password.\n\n"
            "Regards,\n{institution}"
        )
        subject, body = EmailTemplateService().render_typed(db, "welcome", context, fallback_subject, fallback_body)
        send_email_background(str(email), subject, body, kind="welcome")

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

    def face_login(self, db: Session, payload: FaceLoginRequestDto, client_ip: Optional[str] = None) -> TokenResponseDto:
        from app.core.face_analyzer import FaceAnalyzer
        from app.modules.face_encoding.FaceEncodingRepository import FaceEncodingRepository

        analyzer = FaceAnalyzer.get_instance()
        result = analyzer.extract(payload.image_base64)
        if result is None:
            raise UnauthorizedException("No face detected. Please use password.")
        if not result.get("is_real", True):
            raise UnauthorizedException("Spoof detected — please use real face or password.")

        # Rate limit recognition attempts per IP
        import time
        now = time.time()
        if client_ip:
            lst = _face_login_attempts.get(client_ip, [])
            lst = [t for t in lst if now - t < _FACE_LOGIN_WINDOW_SEC]
            if len(lst) >= _FACE_LOGIN_MAX_ATTEMPTS:
                raise UnauthorizedException("Too many face login attempts. Please use password for 5 minutes.")
            lst.append(now)
            _face_login_attempts[client_ip] = lst

        # Find best match using same logic as attendance
        from app.modules.face_encoding.FaceEncodingRepository import FaceEncodingRepository as FER
        import numpy as np
        from typing import List, cast
        from uuid import UUID as U

        all_encodings = FER().get_all_active(db)
        if not all_encodings:
            raise UnauthorizedException("No face enrolled. Contact admin.")

        # Reuse matching logic (cosine, threshold 0.35, margin 0.1)
        # Import here to avoid circular
        from app.modules.attendance.AttendanceService import _find_best_match, MATCH_THRESHOLD
        embedding = result["embedding"]
        matched_user_id, distance, _ = _find_best_match(embedding, all_encodings, MATCH_THRESHOLD)
        if matched_user_id is None:
            raise UnauthorizedException("Face not recognized. Please use password or contact admin.")

        user = self._repo.get_by_id(db, matched_user_id)
        if not user or user.is_deleted or not user.is_active:
            raise UnauthorizedException("User not found or inactive.")

        # Require all 5 angles (strict 5 unique poses) for face login
        encs = FER().get_by_user(db, matched_user_id)
        if len(encs) < 5:
            raise UnauthorizedException("Face enrollment incomplete — need all 5 angles (front, left, right, up, down). Contact admin.")

        # Success: clear rate limit for this IP
        if client_ip and client_ip in _face_login_attempts:
            # Remove successful attempts? Keep but reduce
            try:
                _face_login_attempts[client_ip] = []
            except Exception:
                pass

        access_token = create_access_token(user.id, user.username, user.role)
        return TokenResponseDto(access_token=access_token, expires_in=1800)

    def change_password(self, db: Session, user_id: UUID, payload: ChangePasswordRequestDto) -> bool:
        user = self._repo.get_by_id(db, user_id)
        if not user:
            raise NotFoundException("User not found")

        if not verify_password(payload.current_password, user.password_hash):
            raise UnauthorizedException("Current password is incorrect")

        salt = generate_salt()
        user.password_hash = hash_password(payload.new_password, salt)
        user.password_salt = salt
        with UnitOfWork(db) as uow:
            self._repo.update(db, user)
            uow.commit()
        return True
