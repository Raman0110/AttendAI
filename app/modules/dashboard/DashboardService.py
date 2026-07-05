from datetime import date
from typing import Dict, Any

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.modules.dashboard.Contracts.IDashboardService import IDashboardService
from app.modules.dashboard.Dtos.DashboardResponseDto import DashboardSummaryDto
from app.modules.attendance.AttendanceRepository import AttendanceRepository
from app.modules.face_encoding.FaceEncodingRepository import FaceEncodingRepository
from app.modules.auth.User import User
from app.modules.auth.UserRole import UserRole
from app.modules.auth.Role import Role


class DashboardService(IDashboardService):

    def __init__(self):
        self._attendance_repo = AttendanceRepository()
        self._encoding_repo = FaceEncodingRepository()

    def get_summary(self, db: Session) -> Dict[str, Any]:
        total_students = (
            db.query(func.count(User.id))
            .join(UserRole, UserRole.user_id == User.id)
            .join(Role, Role.id == UserRole.role_id)
            .filter(Role.name == "student", UserRole.is_deleted == False, User.is_deleted == False)
            .scalar()
        ) or 0

        total_enrolled = self._encoding_repo.count(db)

        today = date.today()
        today_records = self._attendance_repo.get_by_date(db, today)
        today_present = sum(1 for r in today_records if r.status == "present")
        today_absent = sum(1 for r in today_records if r.status == "absent")
        today_total = len(today_records)

        attendance_pct = None
        if total_students > 0:
            attendance_pct = round((today_present / total_students) * 100, 2)

        return DashboardSummaryDto(
            total_students=total_students,
            total_enrolled_faces=total_enrolled,
            today_present=today_present,
            today_absent=today_absent,
            today_total=today_total,
            attendance_percentage=attendance_pct,
        ).model_dump()
