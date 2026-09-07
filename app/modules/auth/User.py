from sqlalchemy import Column, String, Boolean, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from app.core.database import Base
from app.core.base_entity import BaseEntity


class User(BaseEntity):
    __tablename__ = "users"
    __table_args__ = {"schema": "auth"}

    username = Column(String(50), unique=True, nullable=False, index=True)
    email = Column(String(100), unique=True, nullable=False, index=True)
    password_hash = Column(String(255), nullable=False)
    password_salt = Column(String(64), nullable=True)
    full_name = Column(String(100), nullable=True)
    phone_number = Column(String(50), nullable=True)
    parent_number = Column(String(50), nullable=True)
    parent_email = Column(String(100), nullable=True)
    is_active = Column(Boolean, nullable=False, default=True)
    is_superuser = Column(Boolean, nullable=False, default=False)
    semester_id = Column(UUID(as_uuid=True), ForeignKey("semester.semesters.id"), nullable=True, index=True)
    program_id = Column(UUID(as_uuid=True), ForeignKey("program.programs.id"), nullable=True, index=True)

    semester = relationship("Semester", foreign_keys=[semester_id])
    program = relationship("Program", foreign_keys=[program_id])
    roles = relationship(
        "Role",
        secondary="auth.user_role",
        primaryjoin="and_(User.id == UserRole.user_id, UserRole.is_deleted == False)",
        secondaryjoin="and_(Role.id == UserRole.role_id, Role.is_deleted == False)",
        viewonly=True,
    )

    @property
    def role(self) -> str | None:
        return self.roles[0].name if self.roles else None
