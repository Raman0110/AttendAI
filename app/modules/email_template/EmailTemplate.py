from typing import Any

from sqlalchemy import Column, Boolean, String, Text
from sqlalchemy.dialects.postgresql import UUID

from app.core.base_entity import BaseEntity


class EmailTemplate(BaseEntity):
    __tablename__ = "email_templates"
    __table_args__ = {"schema": "mail"}

    name = Column(String(255), nullable=False, default="")
    template_type = Column(String(50), nullable=False, default="notice", index=True)
    subject = Column(String(500), nullable=False, default="")
    body = Column(Text, nullable=False, default="")
    is_active = Column(Boolean, nullable=False, default=True, server_default="true")

    def __init__(self, **kwargs: Any):
        super().__init__(**kwargs)