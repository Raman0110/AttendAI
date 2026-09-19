import logging
from typing import List, Optional
from uuid import UUID

from fastapi import Depends, Query, BackgroundTasks, Request
from app.shared.api_router import ApiRouter
from sqlalchemy.orm import Session
from app.modules.audit.AuditService import AuditService

from app.core.database import get_db
from app.core.unit_of_work import UnitOfWork
from app.core.dependencies import get_current_user as get_current_user_dep, get_current_active_user, get_current_admin_user, require_role
from app.modules.auth.User import User
from app.shared.api_response import ApiResponse
from app.shared.response_handler import ResponseHandler
from app.modules.auth.Dtos.AuthRequestDto import (
    UserCreateRequestDto,
    UserLoginRequestDto,
    FaceLoginRequestDto,
    ChangePasswordRequestDto,
    UserUpdateRequestDto,
)
from app.modules.auth.Dtos.AuthResponseDto import UserResponseDto, TokenResponseDto
from app.modules.auth.Dtos.RoleRequestDto import RoleCreateRequestDto, RoleUpdateRequestDto
from app.modules.auth.Dtos.RoleResponseDto import RoleResponseDto
from app.modules.auth.AuthService import AuthService
from app.modules.auth.RoleService import RoleService
from app.modules.auth.Mappers.AuthMapper import AuthMapper
from app.modules.auth.Mappers.RoleMapper import RoleMapper
from app.modules.auth.UserRole import UserRole

logger = logging.getLogger(__name__)

router = ApiRouter(prefix="/api/auth", tags=["Authentication"])
service = AuthService()
role_service = RoleService()
audit_service = AuditService()

def _audit(request: Request, background_tasks: BackgroundTasks, actor_id, actor_name, action, entity_type, entity_id, before, after):
    try:
        ip = request.client.host if request.client else None
        ua = request.headers.get("user-agent") if request.headers else None
        background_tasks.add_task(audit_service.log_async, actor_id, actor_name, action, entity_type, entity_id, before, after, ip, ua)
    except Exception:
        pass


@router.post("/login", response_model=ApiResponse[TokenResponseDto])
def login(request: Request, background_tasks: BackgroundTasks, payload: UserLoginRequestDto, db: Session = Depends(get_db)):
    try:
        token = service.login(db, payload)
        # Audit login success - actor from token's user
        try:
            from app.core.security import decode_token
            data = decode_token(token.access_token)
            _audit(request, background_tasks, data.user_id, data.username, "LOGIN", "auth", None, None, {"username": payload.username, "ip": request.client.host if request.client else None})
        except Exception:
            _audit(request, background_tasks, None, payload.username, "LOGIN", "auth", None, None, {"username": payload.username})
        return ResponseHandler.success(data=token, message="Login successful")
    except Exception as ex:
        logger.error(f"[login] Error: {ex}")
        # Audit failed login
        try:
            _audit(request, background_tasks, None, payload.username, "LOGIN", "auth", None, None, {"username": payload.username, "error": str(ex)})
        except Exception:
            pass
        return ResponseHandler.bad_request(message=str(ex))


@router.post("/face-login", response_model=ApiResponse[TokenResponseDto])
def face_login(request: Request, background_tasks: BackgroundTasks, payload: FaceLoginRequestDto, db: Session = Depends(get_db)):
    try:
        client_ip = request.client.host if request.client else None
        token = service.face_login(db, payload, client_ip=client_ip)
        # Audit face login success
        try:
            from app.core.security import decode_token
            data = decode_token(token.access_token)
            _audit(request, background_tasks, data.user_id, data.username, "LOGIN", "auth", None, None, {"method": "face", "ip": client_ip})
        except Exception:
            _audit(request, background_tasks, None, None, "LOGIN", "auth", None, None, {"method": "face", "ip": client_ip})
        return ResponseHandler.success(data=token, message="Face login successful")
    except Exception as ex:
        logger.error(f"[face_login] Error: {ex}")
        # Audit failed face login
        try:
            ip = request.client.host if request.client else None
            _audit(request, background_tasks, None, None, "LOGIN", "auth", None, None, {"method": "face", "ip": ip, "error": str(ex)})
        except Exception:
            pass
        # Map to 400/401? Use bad_request with 400 for now
        return ResponseHandler.bad_request(message=str(ex))


@router.post("/register", response_model=ApiResponse[UserResponseDto])
def register(request: Request, background_tasks: BackgroundTasks, payload: UserCreateRequestDto, db: Session = Depends(get_db)):
    try:
        user = service.register(db, payload)
        _audit(request, background_tasks, getattr(user, 'id', None), getattr(user, 'username', None) or payload.username, "CREATE", "user", getattr(user, 'id', None), None, {"username": payload.username, "email": str(payload.email) if payload.email else None})
        return ResponseHandler.created(data=user, message="User registered successfully")
    except Exception as ex:
        logger.error(f"[register] Error: {ex}")
        return ResponseHandler.bad_request(message=str(ex))


@router.get("/me", response_model=ApiResponse[UserResponseDto])
def get_current_user(current_user: User = Depends(get_current_user_dep)):
    try:
        return ResponseHandler.success(data=AuthMapper.to_user_response(current_user), message="Current user retrieved successfully")
    except Exception as ex:
        logger.error(f"[get_current_user] Error: {ex}")
        return ResponseHandler.bad_request(message=str(ex))


@router.put("/me", response_model=ApiResponse[UserResponseDto])
def update_current_user(
    payload: UserUpdateRequestDto,
    request: Request,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(require_role(["admin"])),
    db: Session = Depends(get_db),
):
    try:
        before = {"username": current_user.username, "email": current_user.email, "full_name": current_user.full_name}
        user = AuthMapper.apply_update(current_user, payload)
        if payload.role and current_user.is_superuser:
            role = service.resolve_role(db, payload.role)
            service.replace_role(db, current_user, role)
        db.commit()
        db.refresh(current_user)
        after = {"username": current_user.username, "email": current_user.email, "full_name": current_user.full_name}
        _audit(request, background_tasks, current_user.id, current_user.username, "UPDATE", "user", current_user.id, before, after)
        return ResponseHandler.success(data=AuthMapper.to_user_response(current_user), message="User updated successfully")
    except Exception as ex:
        logger.error(f"[update_current_user] Error: {ex}")
        return ResponseHandler.bad_request(message=str(ex))


@router.post("/change-password", response_model=ApiResponse)
def change_password(
    payload: ChangePasswordRequestDto,
    current_user: User = Depends(get_current_user_dep),
    db: Session = Depends(get_db),
):
    try:
        service.change_password(db, current_user.id, payload)
        return ResponseHandler.success(message="Password changed successfully")
    except Exception as ex:
        logger.error(f"[change_password] Error: {ex}")
        return ResponseHandler.bad_request(message=str(ex))


@router.get("/users", response_model=ApiResponse[List[UserResponseDto]])
def get_all_users(
    skip: int = Query(0, ge=0),
    limit: int = Query(10, ge=1, le=100),
    search: Optional[str] = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(["admin", "teacher"])),
):
    try:
        users = service._repo.get_all(db, skip=skip, limit=limit, search=search) if search else service._repo.get_all(db, skip=skip, limit=limit)
        # For search, repository already filtered; pagination via skip/limit already applied if search, else paginate after
        if search:
            # repo already handled search with pagination, but to support frontend total we return filtered
            pass
        return ResponseHandler.success(
            data=[AuthMapper.to_user_response(u) for u in users],
            message="Users retrieved successfully",
        )
    except Exception as ex:
        logger.error(f"[get_all_users] Error: {ex}")
        return ResponseHandler.bad_request(message=str(ex))


@router.get("/users/count", response_model=ApiResponse[int])
def count_users(
    search: Optional[str] = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(["admin", "teacher"])),
):
    try:
        total = service._repo.count(db, search=search)
        return ResponseHandler.success(data=total, message="Users count retrieved successfully")
    except Exception as ex:
        logger.error(f"[count_users] Error: {ex}")
        return ResponseHandler.bad_request(message=str(ex))


@router.get("/users/{user_id}", response_model=ApiResponse[UserResponseDto])
def get_user_by_id(
    user_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(["admin", "teacher"])),
):
    try:
        user = service._repo.get_by_id(db, user_id)
        if not user:
            return ResponseHandler.not_found(message="User not found")
        return ResponseHandler.success(data=AuthMapper.to_user_response(user), message="User retrieved successfully")
    except Exception as ex:
        logger.error(f"[get_user_by_id] Error: {ex}")
        return ResponseHandler.bad_request(message=str(ex))


@router.put("/users/{user_id}", response_model=ApiResponse[UserResponseDto])
def update_user(
    user_id: UUID,
    payload: UserUpdateRequestDto,
    request: Request,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_admin_user),
):
    try:
        user = service._repo.get_by_id(db, user_id)
        if not user:
            return ResponseHandler.not_found(message="User not found")

        if payload.username:
            existing = service._repo.get_by_username(db, payload.username)
            if existing and existing.id != user.id:
                return ResponseHandler.bad_request(message="Username already taken")
        if payload.email:
            existing = service._repo.get_by_email(db, str(payload.email))
            if existing and existing.id != user.id:
                return ResponseHandler.bad_request(message="Email already taken")
        if payload.phone_number:
            phone = payload.phone_number.strip()
            if phone:
                existing = service._repo.get_by_phone_number(db, phone)
                if existing and existing.id != user.id:
                    return ResponseHandler.bad_request(message="Phone number already taken")

        before = {"username": user.username, "email": user.email, "full_name": user.full_name, "is_active": user.is_active}
        user = AuthMapper.apply_update(user, payload)
        # Determine final role after update (payload role or existing)
        check_role = payload.role.lower() if payload.role else (user.role or "").lower() if user.role else ""
        if check_role == "student":
            # For student, parent contact is mandatory - check final user fields after apply_update
            if not user.parent_number or not str(user.parent_number).strip():
                return ResponseHandler.bad_request(message="Parent phone number is required for student role")
            if not user.parent_email or not str(user.parent_email).strip():
                return ResponseHandler.bad_request(message="Parent email is required for student role")
        if payload.role:
            role = service.resolve_role(db, payload.role)
            service.replace_role(db, user, role)

        db.commit()
        db.refresh(user)
        after = {"username": user.username, "email": user.email, "full_name": user.full_name, "is_active": user.is_active}
        _audit(request, background_tasks, current_user.id, current_user.username, "UPDATE", "user", user_id, before, after)
        return ResponseHandler.success(data=AuthMapper.to_user_response(user), message="User updated successfully")
    except Exception as ex:
        logger.error(f"[update_user] Error: {ex}")
        return ResponseHandler.bad_request(message=str(ex))


@router.delete("/users/{user_id}", response_model=ApiResponse)
def delete_user(
    user_id: UUID,
    request: Request,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_admin_user),
):
    try:
        user = service._repo.get_by_id(db, user_id)
        if not user:
            return ResponseHandler.not_found(message="User not found")
        if user.id == current_user.id:
            return ResponseHandler.bad_request(message="Cannot delete yourself")

        before = {"username": user.username, "email": user.email}
        with UnitOfWork(db) as uow:
            service._repo.soft_delete(db, user)
            from app.core.cascade import cascade_on_user_delete
            cascade_on_user_delete(db, user_id)
            uow.commit()
        _audit(request, background_tasks, current_user.id, current_user.username, "DELETE", "user", user_id, before, None)
        return ResponseHandler.deleted(message="User deleted successfully")
    except Exception as ex:
        logger.error(f"[delete_user] Error: {ex}")
        return ResponseHandler.bad_request(message=str(ex))


@router.get("/roles", response_model=ApiResponse[List[RoleResponseDto]])
def get_all_roles(
    search: Optional[str] = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_admin_user),
):
    try:
        roles = role_service.get_all(db, search=search)
        return ResponseHandler.success(data=roles, message="Roles retrieved successfully")
    except Exception as ex:
        logger.error(f"[get_all_roles] Error: {ex}")
        return ResponseHandler.bad_request(message=str(ex))


@router.get("/roles/count", response_model=ApiResponse[int])
def count_roles(
    search: Optional[str] = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_admin_user),
):
    try:
        total = role_service._repo.count(db, search=search)
        return ResponseHandler.success(data=total, message="Roles count retrieved successfully")
    except Exception as ex:
        logger.error(f"[count_roles] Error: {ex}")
        return ResponseHandler.bad_request(message=str(ex))


@router.get("/roles/{role_id}", response_model=ApiResponse[RoleResponseDto])
def get_role_by_id(
    role_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_admin_user),
):
    try:
        role = role_service.get_by_id(db, role_id)
        return ResponseHandler.success(data=role, message="Role retrieved successfully")
    except Exception as ex:
        logger.error(f"[get_role_by_id] Error: {ex}")
        return ResponseHandler.bad_request(message=str(ex))


@router.post("/roles", response_model=ApiResponse[RoleResponseDto])
def create_role(
    payload: RoleCreateRequestDto,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_admin_user),
):
    try:
        role = role_service.create(db, payload)
        return ResponseHandler.created(data=role, message="Role created successfully")
    except Exception as ex:
        logger.error(f"[create_role] Error: {ex}")
        return ResponseHandler.bad_request(message=str(ex))


@router.put("/roles/{role_id}", response_model=ApiResponse[RoleResponseDto])
def update_role(
    role_id: UUID,
    payload: RoleUpdateRequestDto,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_admin_user),
):
    try:
        role = role_service.update(db, role_id, payload)
        return ResponseHandler.success(data=role, message="Role updated successfully")
    except Exception as ex:
        logger.error(f"[update_role] Error: {ex}")
        return ResponseHandler.bad_request(message=str(ex))


@router.delete("/roles/{role_id}", response_model=ApiResponse)
def delete_role(
    role_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_admin_user),
):
    try:
        role_service.delete(db, role_id)
        return ResponseHandler.deleted(message="Role deleted successfully")
    except Exception as ex:
        logger.error(f"[delete_role] Error: {ex}")
        return ResponseHandler.bad_request(message=str(ex))


@router.get("/users/{user_id}/roles", response_model=ApiResponse[List[RoleResponseDto]])
def get_user_roles(
    user_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_admin_user),
):
    try:
        user = service._repo.get_by_id(db, user_id)
        if not user:
            return ResponseHandler.not_found(message="User not found")
        roles = [RoleMapper.to_response(ur.role) for ur in db.query(UserRole).filter(UserRole.user_id == user_id, UserRole.is_deleted == False).all() if ur.role]
        return ResponseHandler.success(data=roles, message="User roles retrieved successfully")
    except Exception as ex:
        logger.error(f"[get_user_roles] Error: {ex}")
        return ResponseHandler.bad_request(message=str(ex))


@router.post("/users/{user_id}/roles", response_model=ApiResponse)
def assign_role_to_user(
    user_id: UUID,
    payload: RoleCreateRequestDto,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_admin_user),
):
    try:
        user = service._repo.get_by_id(db, user_id)
        if not user:
            return ResponseHandler.not_found(message="User not found")
        role = service.resolve_role(db, payload.name)
        existing = db.query(UserRole).filter(UserRole.user_id == user_id, UserRole.role_id == role.id, UserRole.is_deleted == False).first()
        if existing:
            return ResponseHandler.bad_request(message="User already has this role")
        db.add(UserRole(user_id=user.id, role_id=role.id))
        db.commit()
        return ResponseHandler.created(message="Role assigned to user successfully")
    except Exception as ex:
        logger.error(f"[assign_role] Error: {ex}")
        return ResponseHandler.bad_request(message=str(ex))


@router.delete("/users/{user_id}/roles/{role_id}", response_model=ApiResponse)
def remove_role_from_user(
    user_id: UUID,
    role_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_admin_user),
):
    try:
        link = db.query(UserRole).filter(UserRole.user_id == user_id, UserRole.role_id == role_id, UserRole.is_deleted == False).first()
        if not link:
            return ResponseHandler.not_found(message="User-role assignment not found")
        link.is_deleted = True
        db.commit()
        return ResponseHandler.deleted(message="Role removed from user successfully")
    except Exception as ex:
        logger.error(f"[remove_role] Error: {ex}")
        return ResponseHandler.bad_request(message=str(ex))



