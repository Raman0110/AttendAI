from typing import Any

from app.core.base_entity import BaseEntity


class User(BaseEntity):
    username: Any
    email: Any
    password_hash: Any
    password_salt: Any
    full_name: Any
    phone_number: Any
    parent_number: Any
    parent_email: Any
    is_active: Any
    is_superuser: Any
    semester_id: Any
    program_id: Any
    semester: Any
    program: Any
    roles: list[Any]
    role: Any

    def __init__(self, **kwargs: Any) -> None: ...
