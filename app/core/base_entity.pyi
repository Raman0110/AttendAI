from typing import Any


class BaseEntity:
    id: Any
    created_at: Any
    updated_at: Any
    is_deleted: Any

    def __init__(self, **kwargs: Any) -> None: ...
