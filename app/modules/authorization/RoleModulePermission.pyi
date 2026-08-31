from typing import Any

from app.core.audit_entity import AuditEntity


class RoleModulePermission(AuditEntity):
    role_id: Any
    module_permission_id: Any
    role: Any
    module_permission: Any

    def __init__(self, **kwargs: Any) -> None: ...
