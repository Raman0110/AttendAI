from typing import Any

from app.core.base_entity import BaseEntity


class Role(BaseEntity):
    name: Any
    description: Any

    def __init__(self, **kwargs: Any) -> None: ...
