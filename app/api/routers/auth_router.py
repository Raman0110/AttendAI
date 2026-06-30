from typing import List
from uuid import UUID
from fastapi import APIRouter, Depends, status, HTTPException
from sqlalchemy.orm import Session

from app.api.services.auth_service import AuthService, get_current_user_dependency, get_current_superuser_dependency
from app.core.database import get_db
from app.core.unit_of_work import UnitOfWork
from app.shared.api_response import ApiResponse
from app.shared.schemas.auth_schema import (
    UserCreate,
    UserResponse,
    UserUpdate,
    Token,
    UserLogin,
    StudentRegister,
    StudentLogin,
    StudentResponse,
    ChangePassword,
    ResetPassword
)
from app.models.user import User

router = APIRouter(prefix="/auth", tags=["Authentication"])
service = AuthService()

@router.post("/register", response_model=ApiResponse[UserResponse], status_code=status.HTTP_201_CREATED)
def register(payload: UserCreate, db: Session = Depends(get_db)):
    """Register a new user."""
    user = service.register(db, payload)
    return ApiResponse(data=user, message="User registered successfully")

@router.post("/login", response_model=Token)
def login(
    payload: UserLogin,
    db: Session = Depends(get_db)
):
    """Login user and get access token."""
    result = service.login(db, payload.username, payload.password)
    return Token(**result)

@router.post("/student/register", response_model=ApiResponse[StudentResponse], status_code=status.HTTP_201_CREATED)
def student_register(payload: StudentRegister, db: Session = Depends(get_db)):
    """Register a new student with full name, semester, program, email and password."""
    user = service.student_register(db, payload)
    student_response = StudentResponse(
        id=user.id,
        full_name=user.full_name,
        email=user.email,
        semester_id=user.semester_id,
        program_id=user.program_id,
        is_active=user.is_active,
        created_at=user.created_at
    )
    return ApiResponse(data=student_response, message="Student registered successfully")

@router.post("/student/login", response_model=Token)
def student_login(
    payload: StudentLogin,
    db: Session = Depends(get_db)
):
    """Login student by email and get access token."""
    result = service.student_login(db, payload.email, payload.password)
    return Token(**result)

@router.get("/me", response_model=ApiResponse[UserResponse])
def get_current_user(
    current_user: User = Depends(get_current_user_dependency)
):
    """Get current authenticated user."""
    return ApiResponse(data=current_user, message="Current user retrieved successfully")

@router.put("/me", response_model=ApiResponse[UserResponse])
def update_current_user(
    payload: UserUpdate,
    current_user: User = Depends(get_current_user_dependency),
    db: Session = Depends(get_db)
):
    """Update current user."""
    if payload.username:
        existing = service._user_repo.get_by_username(db, payload.username)
        if existing and existing.id != current_user.id:
            raise HTTPException(status_code=409, detail="Username already taken")
        current_user.username = payload.username
    
    if payload.email:
        existing = service._user_repo.get_by_email(db, payload.email)
        if existing and existing.id != current_user.id:
            raise HTTPException(status_code=409, detail="Email already taken")
        current_user.email = payload.email
    
    if payload.full_name is not None:
        current_user.full_name = payload.full_name
    
    if payload.role and current_user.is_superuser:
        role = service.resolve_role(db, payload.role)
        service.replace_role(db, current_user, role)

    db.commit()
    db.refresh(current_user)
    return ApiResponse(data=current_user, message="User updated successfully")

@router.post("/change-password", response_model=ApiResponse[bool])
def change_password(
    payload: ChangePassword,
    current_user: User = Depends(get_current_user_dependency),
    db: Session = Depends(get_db)
):
    """Change current user's password."""
    result = service.change_password(db, current_user.id, payload.current_password, payload.new_password)
    return ApiResponse(data=result, message="Password changed successfully")

@router.get("/users", response_model=ApiResponse[List[UserResponse]])
def get_all_users(
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_superuser_dependency)
):
    """Get all users (admin only)."""
    users = service._user_repo.get_all(db, skip=skip, limit=limit)
    return ApiResponse(data=users, message="Users retrieved successfully")

@router.get("/users/{user_id}", response_model=ApiResponse[UserResponse])
def get_user_by_id(
    user_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_superuser_dependency)
):
    """Get user by ID (admin only)."""
    user = service._user_repo.get_by_id(db, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return ApiResponse(data=user, message="User retrieved successfully")

@router.put("/users/{user_id}", response_model=ApiResponse[UserResponse])
def update_user(
    user_id: UUID,
    payload: UserUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_superuser_dependency)
):
    """Update user (admin only)."""
    user = service._user_repo.get_by_id(db, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    if payload.username:
        existing = service._user_repo.get_by_username(db, payload.username)
        if existing and existing.id != user.id:
            raise HTTPException(status_code=409, detail="Username already taken")
        user.username = payload.username
    
    if payload.email:
        existing = service._user_repo.get_by_email(db, payload.email)
        if existing and existing.id != user.id:
            raise HTTPException(status_code=409, detail="Email already taken")
        user.email = payload.email
    
    if payload.full_name is not None:
        user.full_name = payload.full_name
    if payload.role is not None:
        role = service.resolve_role(db, payload.role)
        service.replace_role(db, user, role)
    if payload.is_active is not None:
        user.is_active = payload.is_active
    
    db.commit()
    db.refresh(user)
    return ApiResponse(data=user, message="User updated successfully")

@router.delete("/users/{user_id}", response_model=ApiResponse[None])
def delete_user(
    user_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_superuser_dependency)
):
    """Delete user (admin only)."""
    user = service._user_repo.get_by_id(db, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    if user.id == current_user.id:
        raise HTTPException(status_code=400, detail="Cannot delete yourself")
    
    with UnitOfWork(db) as uow:
        service._user_repo.soft_delete(db, user)
        uow.commit()
    
    return ApiResponse(data=None, message="User deleted successfully")