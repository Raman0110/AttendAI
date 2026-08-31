from typing import Any

from app.core.audit_entity import AuditEntity


class UserRole(AuditEntity):
    role_id: Any
    user_id: Any
    role: Any
    user: Any

    def __init__(self, **kwargs: Any) -> None: ...
