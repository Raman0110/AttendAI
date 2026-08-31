from typing import Any

from app.core.base_entity import BaseEntity


class Subject(BaseEntity):
    name: Any
    code: Any
    description: Any
    duration: Any

    def __init__(self, **kwargs: Any) -> None: ...
