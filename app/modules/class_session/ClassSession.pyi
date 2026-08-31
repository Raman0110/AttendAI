from typing import Any

from app.core.base_entity import BaseEntity


class ClassSession(BaseEntity):
    program_id: Any
    semester_id: Any
    subject_id: Any
    teacher_id: Any
    date: Any
    topic: Any
    started_at: Any
    ended_at: Any
    program: Any
    semester: Any
    subject: Any
    teacher: Any

    def __init__(self, **kwargs: Any) -> None: ...
