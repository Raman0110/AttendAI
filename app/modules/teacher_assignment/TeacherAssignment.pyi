from typing import Any

from app.core.audit_entity import AuditEntity


class TeacherAssignment(AuditEntity):
    teacher_id: Any
    program_id: Any
    semester_id: Any
    subject_id: Any
    teacher: Any
    program: Any
    semester: Any
    subject: Any

    def __init__(self, **kwargs: Any) -> None: ...
