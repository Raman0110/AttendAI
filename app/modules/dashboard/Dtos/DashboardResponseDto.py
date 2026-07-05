from typing import Any, Dict, List, Optional
from uuid import UUID
from pydantic import BaseModel


class RecentAttendanceItem(BaseModel):
    id: UUID
    user_name: str
    status: str
    timestamp: str


class DashboardSummaryDto(BaseModel):
    total_students: int
    total_enrolled_faces: int
    total_roles: int
    today_present: int
    today_absent: int
    today_total: int
    attendance_percentage: Optional[float] = None
    recent_attendance: List[Dict[str, Any]] = []
    attendance_by_day: List[Dict[str, Any]] = []


class TeacherDashboardSummaryDto(BaseModel):
    total_students: int
    total_enrolled_faces: int
    today_present: int
    today_absent: int
    today_total: int
    attendance_percentage: Optional[float] = None
    recent_attendance: List[Dict[str, Any]] = []


class StudentDashboardSummaryDto(BaseModel):
    total_classes: int
    present: int
    absent: int
    attendance_percentage: Optional[float] = None
    recent_attendance: List[Dict[str, Any]] = []
