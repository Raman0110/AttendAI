from enum import Enum


class AttendanceStatus(str, Enum):
    PRESENT = "present"
    ABSENT = "absent"
    LATE = "late"


class UserRole(str, Enum):
    ADMIN = "admin"
    SUPER_ADMIN = "super_admin"