from sqlalchemy import Column, String
from sqlalchemy.dialects.postgresql import UUID
from app.core.base_entity import BaseEntity


class Role(BaseEntity):
    __tablename__ = "roles"

    name = Column(String(50), unique=True, nullable=False, index=True)
    description = Column(String(255), nullable=True)

    def __repr__(self):
        return f"<Role(name={self.name})>"
