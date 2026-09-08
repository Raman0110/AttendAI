from typing import Any

from app.core.base_entity import BaseEntity

DEFAULT_EMAIL_SETTING_ID: str


class EmailSetting(BaseEntity):
    __tablename__ = "email_settings"
    __table_args__ = {"schema": "mail"}

    provider: Any
    server: Any
    port: Any
    sender_name: Any
    sender_email: Any
    username: Any
    password: Any

    def __init__(self, **kwargs: Any) -> None: ...
