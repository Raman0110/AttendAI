from typing import Any

from app.core.base_entity import BaseEntity


class AttendanceRecord(BaseEntity):
    user_id: Any
    subject_id: Any
    date: Any
    time: Any
    status: Any
    confidence: Any
    user: Any
    subject: Any

    def __init__(self, **kwargs: Any) -> None: ...
