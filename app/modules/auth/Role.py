from sqlalchemy import Column, String
from app.core.base_entity import BaseEntity


class Role(BaseEntity):
    __tablename__ = "roles"
    __table_args__ = {"schema": "auth"}

    name = Column(String(50), unique=True, nullable=False, index=True)
    description = Column(String(255), nullable=True)
