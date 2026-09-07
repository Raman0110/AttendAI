import uuid
from typing import Any

from sqlalchemy import Column, Integer, String
from sqlalchemy.dialects.postgresql import UUID

from app.core.base_entity import BaseEntity

DEFAULT_EMAIL_SETTING_ID = "00000000-0000-0000-0000-000000000001"


class EmailSetting(BaseEntity):
    __tablename__ = "email_settings"
    __table_args__ = {"schema": "mail"}

    id = Column(
        UUID(as_uuid=True),
        primary_key=True,
        default=lambda: uuid.UUID(DEFAULT_EMAIL_SETTING_ID),
        index=True,
    )
    provider = Column(String(50), nullable=False, default="SMTP", server_default="SMTP")
    server = Column(String(255), nullable=False, default="", server_default="")
    port = Column(Integer, nullable=False, default=587, server_default="587")
    sender_name = Column(String(255), nullable=False, default="", server_default="")
    sender_email = Column(String(255), nullable=False, default="", server_default="")
    username = Column(String(255), nullable=False, default="", server_default="")
    password = Column(String(512), nullable=True)

    def __init__(self, **kwargs: Any):
        super().__init__(**kwargs)