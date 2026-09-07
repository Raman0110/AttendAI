from typing import Any, Dict, List, Optional
from uuid import UUID
from pydantic import BaseModel


class RecentAttendanceItem(BaseModel):
    id: UUID
    user_name: str
    status: str
    timestamp: str


class AttendanceByDayDto(BaseModel):
    date: str
    present: int
    late: int
    absent: int
    total: int
    percentage: Optional[float] = None


class SubjectBreakdownDto(BaseModel):
    subject_id: UUID
    subject_name: str
    total: int
    present: int
    late: int
    absent: int
    percentage: Optional[float] = None


class StudentRankDto(BaseModel):
    user_id: UUID
    user_name: str
    total_days: int
    present: int
    late: int
    absent: int
    percentage: Optional[float] = None


class DashboardSummaryDto(BaseModel):
    total_students: int
    total_enrolled_faces: int
    total_roles: int
    today_present: int
    today_absent: int
    today_late: int
    today_total: int
    attendance_percentage: Optional[float] = None
    recent_attendance: List[Dict[str, Any]] = []
    attendance_by_day: List[AttendanceByDayDto] = []
    subject_breakdown: List[SubjectBreakdownDto] = []
    at_risk_students: List[StudentRankDto] = []


class TeacherDashboardSummaryDto(BaseModel):
    total_students: int
    total_enrolled_faces: int
    today_present: int
    today_absent: int
    today_late: int
    today_total: int
    attendance_percentage: Optional[float] = None
    recent_attendance: List[Dict[str, Any]] = []
    attendance_by_day: List[AttendanceByDayDto] = []
    subject_breakdown: List[SubjectBreakdownDto] = []
    at_risk_students: List[StudentRankDto] = []


class StudentDashboardSummaryDto(BaseModel):
    total_classes: int
    present: int
    late: int
    absent: int
    attendance_percentage: Optional[float] = None
    recent_attendance: List[Dict[str, Any]] = []
    attendance_by_day: List[AttendanceByDayDto] = []
