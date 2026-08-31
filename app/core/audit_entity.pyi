from typing import Any


class AuditEntity:
    id: Any
    created_date: Any
    modified_date: Any
    created_by: Any
    modified_by: Any
    is_active: Any
    is_deleted: Any
    deleted_by: Any
    deleted_date: Any

    def __init__(self, **kwargs: Any) -> None: ...
