from typing import Any

from app.core.audit_entity import AuditEntity


class Permission(AuditEntity):
    name: Any
    alias: Any
    description: Any
    sort_order: Any

    def __init__(self, **kwargs: Any) -> None: ...
