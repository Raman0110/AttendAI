from typing import Any

from app.core.audit_entity import AuditEntity


class ProgramSemester(AuditEntity):
    program_id: Any
    semester_id: Any
    program: Any
    semester: Any

    def __init__(self, **kwargs: Any) -> None: ...
