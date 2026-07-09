from datetime import date
from typing import Any, Dict, List, Optional
from uuid import UUID

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.modules.dashboard.Contracts.IDashboardService import IDashboardService
from app.modules.dashboard.Dtos.DashboardResponseDto import DashboardSummaryDto, TeacherDashboardSummaryDto, StudentDashboardSummaryDto
from app.modules.attendance.AttendanceRepository import AttendanceRepository
from app.modules.attendance.Mappers.AttendanceMapper import AttendanceMapper
from app.modules.face_encoding.FaceEncodingRepository import FaceEncodingRepository
from app.modules.auth.User import User
from app.modules.auth.UserRole import UserRole
from app.modules.auth.Role import Role
from app.modules.teacher_assignment.TeacherAssignmentRepository import TeacherAssignmentRepository


class DashboardService(IDashboardService):

    def __init__(self):
        self._attendance_repo = AttendanceRepository()
        self._encoding_repo = FaceEncodingRepository()
        self._assignment_repo = TeacherAssignmentRepository()

    def get_summary(self, db: Session) -> Dict[str, Any]:
        total_students = (
            db.query(func.count(User.id))
            .join(UserRole, UserRole.user_id == User.id)
            .join(Role, Role.id == UserRole.role_id)
            .filter(Role.name == "student", UserRole.is_deleted == False, User.is_deleted == False)
            .scalar()
        ) or 0

        total_roles = db.query(func.count(Role.id)).filter(Role.is_deleted == False).scalar() or 0

        total_enrolled = self._encoding_repo.count(db)

        today = date.today()
        today_records = self._attendance_repo.get_by_date(db, today)
        today_present = sum(1 for r in today_records if r.status == "present")
        today_absent = sum(1 for r in today_records if r.status == "absent")
        today_total = len(today_records)

        attendance_pct = None
        if total_students > 0:
            attendance_pct = round((today_present / total_students) * 100, 2)

        recent_attendance: List[Dict[str, Any]] = []
        try:
            recent = self._attendance_repo.get_by_date(db, today)
            for r in recent:
                resp = AttendanceMapper.to_response(r)
                recent_attendance.append({
                    "id": str(resp.id),
                    "user_name": resp.user_name or str(resp.user_id)[:8],
                    "status": resp.status,
                    "timestamp": f"{resp.date}T{resp.time}",
                })
        except Exception:
            recent_attendance = []

        return DashboardSummaryDto(
            total_students=total_students,
            total_enrolled_faces=total_enrolled,
            total_roles=total_roles,
            today_present=today_present,
            today_absent=today_absent,
            today_total=today_total,
            attendance_percentage=attendance_pct,
            recent_attendance=recent_attendance,
            attendance_by_day=[],
        ).model_dump()

    def get_teacher_summary(self, db: Session, teacher_id: UUID) -> Dict[str, Any]:
        assignments = self._assignment_repo.get_by_teacher(db, teacher_id)
        program_ids = list(set(a.program_id for a in assignments))
        semester_ids = list(set(a.semester_id for a in assignments))

        total_students = 0
        total_enrolled = 0
        today_present = 0
        today_absent = 0
        today_total = 0
        recent_attendance: List[Dict[str, Any]] = []

        if not program_ids or not semester_ids:
            return TeacherDashboardSummaryDto(
                total_students=0, total_enrolled_faces=0,
                today_present=0, today_absent=0, today_total=0,
                attendance_percentage=None, recent_attendance=[],
            ).model_dump()

        total_students = (
            db.query(func.count(User.id))
            .join(UserRole, UserRole.user_id == User.id)
            .join(Role, Role.id == UserRole.role_id)
            .filter(
                Role.name == "student",
                UserRole.is_deleted == False,
                User.is_deleted == False,
                User.program_id.in_(program_ids),
                User.semester_id.in_(semester_ids),
            )
            .scalar()
        ) or 0

        total_enrolled = (
            db.query(func.count(User.id))
            .join(UserRole, UserRole.user_id == User.id)
            .join(Role, Role.id == UserRole.role_id)
            .filter(
                Role.name == "student",
                UserRole.is_deleted == False,
                User.is_deleted == False,
                User.program_id.in_(program_ids),
                User.semester_id.in_(semester_ids),
            )
            .scalar()
        ) or 0

        today = date.today()
        from app.modules.attendance.AttendanceRecord import AttendanceRecord
        today_records = (
            db.query(AttendanceRecord)
            .filter(
                AttendanceRecord.date == today,
                AttendanceRecord.is_deleted == False,
            )
            .all()
        )
        today_present = sum(1 for r in today_records if r.status == "present")
        today_absent = sum(1 for r in today_records if r.status == "absent")
        today_total = len(today_records)

        attendance_pct = None
        if total_students > 0:
            attendance_pct = round((today_present / total_students) * 100, 2)

        try:
            recent = (
                db.query(AttendanceRecord)
                .join(User, AttendanceRecord.user_id == User.id)
                .filter(
                    AttendanceRecord.date == today,
                    AttendanceRecord.is_deleted == False,
                    User.program_id.in_(program_ids),
                    User.semester_id.in_(semester_ids),
                )
                .order_by(AttendanceRecord.created_at.desc())
                .all()
            )
            for r in recent:
                resp = AttendanceMapper.to_response(r)
                recent_attendance.append({
                    "id": str(resp.id),
                    "user_name": resp.user_name or str(resp.user_id)[:8],
                    "status": resp.status,
                    "timestamp": f"{resp.date}T{resp.time}",
                })
        except Exception:
            recent_attendance = []

        return TeacherDashboardSummaryDto(
            total_students=total_students,
            total_enrolled_faces=total_enrolled,
            today_present=today_present,
            today_absent=today_absent,
            today_total=today_total,
            attendance_percentage=attendance_pct,
            recent_attendance=recent_attendance,
        ).model_dump()

    def get_student_summary(self, db: Session, student_id: UUID) -> Dict[str, Any]:
        from app.modules.attendance.AttendanceRecord import AttendanceRecord

        total_classes = (
            db.query(func.count(AttendanceRecord.id))
            .filter(AttendanceRecord.user_id == student_id, AttendanceRecord.is_deleted == False)
            .scalar()
        ) or 0

        present = (
            db.query(func.count(AttendanceRecord.id))
            .filter(
                AttendanceRecord.user_id == student_id,
                AttendanceRecord.status == "present",
                AttendanceRecord.is_deleted == False,
            )
            .scalar()
        ) or 0

        absent = (
            db.query(func.count(AttendanceRecord.id))
            .filter(
                AttendanceRecord.user_id == student_id,
                AttendanceRecord.status == "absent",
                AttendanceRecord.is_deleted == False,
            )
            .scalar()
        ) or 0

        attendance_pct = None
        if total_classes > 0:
            attendance_pct = round((present / total_classes) * 100, 2)

        today = date.today()
        recent_records = (
            db.query(AttendanceRecord)
            .filter(
                AttendanceRecord.user_id == student_id,
                AttendanceRecord.date == today,
                AttendanceRecord.is_deleted == False,
            )
            .order_by(AttendanceRecord.date.desc())
            .all()
        )
        recent_attendance: List[Dict[str, Any]] = []
        for r in recent_records:
            resp = AttendanceMapper.to_response(r)
            recent_attendance.append({
                "id": str(resp.id),
                "user_name": resp.user_name or str(resp.user_id)[:8],
                "status": resp.status,
                "timestamp": f"{resp.date}T{resp.time}",
            })

        return StudentDashboardSummaryDto(
            total_classes=total_classes,
            present=present,
            absent=absent,
            attendance_percentage=attendance_pct,
            recent_attendance=recent_attendance,
        ).model_dump()
