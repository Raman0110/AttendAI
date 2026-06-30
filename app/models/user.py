from sqlalchemy import Column, String, Boolean, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from app.core.database import Base
from app.core.base_entity import BaseEntity
import uuid

class User(BaseEntity):
    __tablename__ = "users"

    username = Column(String(50), unique=True, nullable=False, index=True)
    email = Column(String(100), unique=True, nullable=False, index=True)
    password_hash = Column(String(255), nullable=False)
    full_name = Column(String(100), nullable=True)
    is_active = Column(Boolean, nullable=False, default=True)
    is_superuser = Column(Boolean, nullable=False, default=False)
    semester_id = Column(UUID(as_uuid=True), ForeignKey("semesters.id"), nullable=True, index=True)
    program_id = Column(UUID(as_uuid=True), ForeignKey("programs.id"), nullable=True, index=True)

    semester = relationship("Semester", foreign_keys=[semester_id])
    program = relationship("Program", foreign_keys=[program_id])
    roles = relationship(
        "Role",
        secondary="user_role",
        primaryjoin="and_(User.id == UserRole.user_id, UserRole.is_deleted == False)",
        secondaryjoin="and_(Role.id == UserRole.role_id, Role.is_deleted == False)",
        viewonly=True,
    )

    @property
    def role(self) -> str | None:
        """Role name resolved from the roles table via user_role, not a hardcoded value."""
        return self.roles[0].name if self.roles else None

    def __repr__(self):
        return f"<User(username={self.username}, email={self.email})>"