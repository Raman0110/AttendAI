from sqlalchemy import Column, String, Index, text
from app.core.base_entity import BaseEntity


class Role(BaseEntity):
    __tablename__ = "roles"
    __table_args__ = (
        Index("uq_roles_name_active", "name", unique=True, postgresql_where=text("is_deleted = false")),
        {"schema": "auth"},
    )

    name = Column(String(50), unique=False, nullable=False, index=True)
    description = Column(String(255), nullable=True)
