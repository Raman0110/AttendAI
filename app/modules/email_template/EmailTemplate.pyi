from typing import Any

from app.core.base_entity import BaseEntity


class EmailTemplate(BaseEntity):
    __tablename__ = "email_templates"
    __table_args__ = {"schema": "mail"}

    name: Any
    template_type: Any
    subject: Any
    body: Any
    is_active: Any

    def __init__(self, **kwargs: Any) -> None: ...