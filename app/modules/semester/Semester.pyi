from typing import Any

from app.core.audit_entity import AuditEntity


class Semester(AuditEntity):
    name: Any
    code: Any
    description: Any
    sort_order: Any

    def __init__(self, **kwargs: Any) -> None: ...
