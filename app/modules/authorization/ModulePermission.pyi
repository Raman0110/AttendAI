from typing import Any

from app.core.audit_entity import AuditEntity


class ModulePermission(AuditEntity):
    permission_id: Any
    module_id: Any
    permission: Any
    module: Any

    def __init__(self, **kwargs: Any) -> None: ...
