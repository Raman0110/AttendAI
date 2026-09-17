from datetime import date, timedelta
from typing import Any, Dict, List, Optional
from uuid import UUID

from sqlalchemy import func, case, or_, and_
from sqlalchemy.orm import Session

from app.modules.dashboard.Contracts.IDashboardService import IDashboardService
from app.modules.dashboard.Dtos.DashboardResponseDto import DashboardSummaryDto, TeacherDashboardSummaryDto, StudentDashboardSummaryDto
from app.modules.attendance.AttendanceRepository import AttendanceRepository
from app.modules.attendance.AttendanceRecord import AttendanceRecord
from app.modules.attendance.Mappers.AttendanceMapper import AttendanceMapper
from app.modules.face_encoding.FaceEncoding import FaceEncoding
from app.modules.face_encoding.FaceEncodingRepository import FaceEncodingRepository
from app.modules.auth.User import User
from app.modules.auth.UserRole import UserRole
from app.modules.auth.Role import Role
from app.modules.teacher_assignment.TeacherAssignmentRepository import TeacherAssignmentRepository
from app.modules.class_session.ClassSession import ClassSession
from app.modules.subject.Subject import Subject
from app.modules.holiday.HolidayRepository import HolidayRepository


class DashboardService(IDashboardService):

    def __init__(self):
        self._attendance_repo = AttendanceRepository()
        self._encoding_repo = FaceEncodingRepository()
        self._assignment_repo = TeacherAssignmentRepository()
        self._holiday_repo = HolidayRepository()

    def _resolve_range(self, start_date: Optional[date], end_date: Optional[date]):
        if start_date and end_date:
            return start_date, end_date
        if start_date and not end_date:
            return start_date, date.today()
        if end_date and not start_date:
            return end_date - timedelta(days=29), end_date
        # default last 30 days inclusive (Option A: wider window so global at-risk shows even without filters)
        end = date.today()
        start = end - timedelta(days=29)
        return start, end

    def _get_filtered_student_ids(self, db: Session, program_id: Optional[UUID], semester_id: Optional[UUID], teacher_id: Optional[UUID] = None):
        # Returns (assignments, prog_ids, sem_ids) - kept for backward compat, but new code uses tuple OR for correctness
        if teacher_id:
            assignments = self._assignment_repo.get_by_teacher(db, teacher_id)
            if not assignments:
                return None, [], []
            # Check explicit filters against assignments (tuple, not independent IN)
            if program_id or semester_id:
                # If explicit filter provided but no assignment matches that exact filter, return empty to indicate no access
                matched = [a for a in assignments if (not program_id or a.program_id == program_id) and (not semester_id or a.semester_id == semester_id)]
                if not matched:
                    return assignments, [], []
            prog_ids = set(a.program_id for a in assignments)
            sem_ids = set(a.semester_id for a in assignments)
            if program_id:
                prog_ids = {program_id} if program_id in prog_ids else set()
            if semester_id:
                sem_ids = {semester_id} if semester_id in sem_ids else set()
            return assignments, list(prog_ids), list(sem_ids)
        # No teacher filter
        prog_ids = [program_id] if program_id else []
        sem_ids = [semester_id] if semester_id else []
        return None, prog_ids, sem_ids

    def _teacher_user_filter(self, teacher_id: Optional[UUID], program_id: Optional[UUID], semester_id: Optional[UUID], db: Session):
        """Return OR filter for User.program/semester matching assigned pairs, or None if no teacher."""
        if not teacher_id:
            return None
        assignments = self._assignment_repo.get_by_teacher(db, teacher_id)
        if not assignments:
            return False  # no assignments -> no results
        # Filter assignments to requested scope
        filtered = [a for a in assignments if (not program_id or a.program_id == program_id) and (not semester_id or a.semester_id == semester_id)]
        if not filtered and (program_id or semester_id):
            return False  # explicit filter not assigned
        # Build OR of (program, semester) pairs
        pairs = set((a.program_id, a.semester_id) for a in (filtered if (program_id or semester_id) else assignments))
        if not pairs:
            return False
        return or_(*[and_(User.program_id == p, User.semester_id == s) for p, s in pairs])

    def _teacher_session_filter(self, teacher_id: Optional[UUID], program_id: Optional[UUID], semester_id: Optional[UUID], subject_id: Optional[UUID], db: Session):
        """Return OR filter for ClassSession/AttendanceRecord program/semester/subject matching assigned triples."""
        if not teacher_id:
            return None
        assignments = self._assignment_repo.get_by_teacher(db, teacher_id)
        if not assignments:
            return False
        filtered = [a for a in assignments if (not program_id or a.program_id == program_id) and (not semester_id or a.semester_id == semester_id) and (not subject_id or a.subject_id == subject_id)]
        if not filtered and (program_id or semester_id or subject_id):
            return False
        triples = set((a.program_id, a.semester_id, a.subject_id) for a in (filtered if (program_id or semester_id or subject_id) else assignments))
        if not triples:
            return False
        # For ClassSession we need program/semester/subject
        # Caller will apply to appropriate table; return list of triples for OR construction
        return triples

    def _count_students(self, db: Session, program_id: Optional[UUID], semester_id: Optional[UUID], teacher_id: Optional[UUID] = None) -> int:
        # Teacher sees only assigned program/semester pairs (tuple OR, not independent IN)
        teacher_filter = self._teacher_user_filter(teacher_id, program_id, semester_id, db)
        if teacher_filter is False:
            return 0
        q = db.query(func.count(User.id)).join(UserRole, UserRole.user_id == User.id).join(Role, Role.id == UserRole.role_id).filter(Role.name == "student", UserRole.is_deleted == False, User.is_deleted == False)
        if teacher_filter is not None:
            q = q.filter(teacher_filter)
        else:
            if program_id:
                q = q.filter(User.program_id == program_id)
            if semester_id:
                q = q.filter(User.semester_id == semester_id)
        return q.scalar() or 0

    def _count_enrolled(self, db: Session, program_id: Optional[UUID], semester_id: Optional[UUID], teacher_id: Optional[UUID] = None) -> int:
        teacher_filter = self._teacher_user_filter(teacher_id, program_id, semester_id, db)
        if teacher_filter is False:
            return 0
        q = db.query(func.count(func.distinct(FaceEncoding.user_id))).join(User, User.id == FaceEncoding.user_id).join(UserRole, UserRole.user_id == User.id).join(Role, Role.id == UserRole.role_id).filter(FaceEncoding.is_deleted == False, Role.name == "student", UserRole.is_deleted == False, User.is_deleted == False)
        if teacher_filter is not None:
            q = q.filter(teacher_filter)
        else:
            if program_id:
                q = q.filter(User.program_id == program_id)
            if semester_id:
                q = q.filter(User.semester_id == semester_id)
        return q.scalar() or 0

    def _get_today_counts(self, db: Session, program_id: Optional[UUID], semester_id: Optional[UUID], subject_id: Optional[UUID], teacher_id: Optional[UUID] = None):
        today = date.today()
        q = db.query(AttendanceRecord).filter(AttendanceRecord.date == today, AttendanceRecord.is_deleted == False)
        if teacher_id:
            triples = self._teacher_session_filter(teacher_id, program_id, semester_id, subject_id, db)
            if triples is False:
                return 0, 0, 0, 0, []
            if triples is not None:
                # Need join for User program/semester
                q = q.join(User, AttendanceRecord.user_id == User.id)
                q = q.filter(or_(*[and_(User.program_id == p, User.semester_id == s, AttendanceRecord.subject_id == subj) for p, s, subj in triples]))
            else:
                if subject_id:
                    q = q.filter(AttendanceRecord.subject_id == subject_id)
        else:
            if subject_id:
                q = q.filter(AttendanceRecord.subject_id == subject_id)
            if program_id or semester_id:
                q = q.join(User, AttendanceRecord.user_id == User.id)
                if program_id:
                    q = q.filter(User.program_id == program_id)
                if semester_id:
                    q = q.filter(User.semester_id == semester_id)
        records = q.all()
        present = sum(1 for r in records if r.status == "present")
        late = sum(1 for r in records if r.status == "late")
        absent = sum(1 for r in records if r.status == "absent")
        total = len(records)
        return present, late, absent, total, records

    def _get_attendance_by_day(self, db: Session, program_id: Optional[UUID], semester_id: Optional[UUID], subject_id: Optional[UUID], start_date: Optional[date], end_date: Optional[date], teacher_id: Optional[UUID] = None):
        s, e = self._resolve_range(start_date, end_date)
        q = db.query(
            AttendanceRecord.date.label("d"),
            func.count(AttendanceRecord.id).label("total"),
            func.sum(case((AttendanceRecord.status == "present", 1), else_=0)).label("present"),
            func.sum(case((AttendanceRecord.status == "late", 1), else_=0)).label("late"),
            func.sum(case((AttendanceRecord.status == "absent", 1), else_=0)).label("absent"),
        ).filter(AttendanceRecord.date >= s, AttendanceRecord.date <= e, AttendanceRecord.is_deleted == False)
        if teacher_id:
            triples = self._teacher_session_filter(teacher_id, program_id, semester_id, subject_id, db)
            if triples is False:
                return []
            if triples is not None:
                q = q.join(User, AttendanceRecord.user_id == User.id)
                q = q.filter(or_(*[and_(User.program_id == p, User.semester_id == s, AttendanceRecord.subject_id == subj) for p, s, subj in triples]))
            else:
                if subject_id:
                    q = q.filter(AttendanceRecord.subject_id == subject_id)
        else:
            if subject_id:
                q = q.filter(AttendanceRecord.subject_id == subject_id)
            if program_id or semester_id:
                q = q.join(User, AttendanceRecord.user_id == User.id)
                if program_id:
                    q = q.filter(User.program_id == program_id)
                if semester_id:
                    q = q.filter(User.semester_id == semester_id)
        q = q.group_by(AttendanceRecord.date).order_by(AttendanceRecord.date)
        rows = q.all()
        # Build map date->counts
        data = []
        # Ensure every date in range appears (even 0)
        row_map = {r.d: r for r in rows}
        cur = s
        while cur <= e:
            r = row_map.get(cur)
            if r:
                total = int(r.total or 0)
                present = int(r.present or 0)
                late = int(r.late or 0)
                absent = int(r.absent or 0)
            else:
                total = present = late = absent = 0
            pct = round(((present + late) / total * 100) if total else 0, 1) if total else None
            # Alternative percentage vs enrolled, but use total for day
            data.append({"date": cur.isoformat(), "present": present, "late": late, "absent": absent, "total": total, "percentage": pct})
            cur += timedelta(days=1)
        return data

    def _get_subject_breakdown(self, db: Session, program_id: Optional[UUID], semester_id: Optional[UUID], start_date: Optional[date], end_date: Optional[date], teacher_id: Optional[UUID] = None):
        s, e = self._resolve_range(start_date, end_date)
        q = db.query(
            AttendanceRecord.subject_id,
            Subject.name.label("subject_name"),
            func.count(AttendanceRecord.id).label("total"),
            func.sum(case((AttendanceRecord.status == "present", 1), else_=0)).label("present"),
            func.sum(case((AttendanceRecord.status == "late", 1), else_=0)).label("late"),
            func.sum(case((AttendanceRecord.status == "absent", 1), else_=0)).label("absent"),
        ).join(Subject, Subject.id == AttendanceRecord.subject_id).filter(AttendanceRecord.date >= s, AttendanceRecord.date <= e, AttendanceRecord.is_deleted == False, Subject.is_deleted == False)
        if teacher_id:
            triples = self._teacher_session_filter(teacher_id, program_id, semester_id, None, db)
            if triples is False:
                return []
            if triples is not None:
                q = q.join(User, AttendanceRecord.user_id == User.id)
                # For subject breakdown, filter to assigned program/semester/subject triples
                # Need to handle that subject breakdown groups by subject, but triple filter includes subject
                # If teacher has multiple subjects, include all
                q = q.filter(or_(*[and_(User.program_id == p, User.semester_id == s, AttendanceRecord.subject_id == subj) for p, s, subj in triples]))
            else:
                if program_id or semester_id:
                    q = q.join(User, AttendanceRecord.user_id == User.id)
                    if program_id:
                        q = q.filter(User.program_id == program_id)
                    if semester_id:
                        q = q.filter(User.semester_id == semester_id)
        else:
            if program_id or semester_id:
                q = q.join(User, AttendanceRecord.user_id == User.id)
                if program_id:
                    q = q.filter(User.program_id == program_id)
                if semester_id:
                    q = q.filter(User.semester_id == semester_id)
        q = q.group_by(AttendanceRecord.subject_id, Subject.name).order_by(Subject.name)
        rows = q.all()
        result = []
        for r in rows:
            total = int(r.total or 0)
            present = int(r.present or 0)
            late = int(r.late or 0)
            absent = int(r.absent or 0)
            pct = round(((present + late) / total * 100) if total else 0, 1) if total else None
            result.append({"subject_id": str(r.subject_id), "subject_name": r.subject_name, "total": total, "present": present, "late": late, "absent": absent, "percentage": pct})
        return result

    def _get_student_ranking(self, db: Session, program_id: Optional[UUID], semester_id: Optional[UUID], subject_id: Optional[UUID], start_date: Optional[date], end_date: Optional[date], teacher_id: Optional[UUID] = None, limit: int = 20):
        s, e = self._resolve_range(start_date, end_date)
        # Option A: always derive total_days from ended ClassSessions, even when filters are None (institution-wide)
        q_total = db.query(func.count(ClassSession.id)).filter(ClassSession.date >= s, ClassSession.date <= e, ClassSession.ended_at != None, ClassSession.is_deleted == False)
        if program_id:
            q_total = q_total.filter(ClassSession.program_id == program_id)
        if semester_id:
            q_total = q_total.filter(ClassSession.semester_id == semester_id)
        if subject_id:
            q_total = q_total.filter(ClassSession.subject_id == subject_id)
        if teacher_id:
            triples = self._teacher_session_filter(teacher_id, program_id, semester_id, subject_id, db)
            if triples is False:
                return []
            if triples is not None:
                q_total = q_total.filter(or_(*[and_(ClassSession.program_id == p, ClassSession.semester_id == s, ClassSession.subject_id == subj) for p, s, subj in triples]))
        total_days = q_total.scalar() or 0
        # Subtract holidays distinct in range for this program scope
        try:
            prog_for_holiday = program_id  # None means institute-wide, count all holidays globally
            holiday_dates = self._holiday_repo.get_distinct_dates_in_range(db, prog_for_holiday, s, e) if total_days>0 else set()
            # Need overlapping with session dates for accurate subtraction when multiple programs
            if holiday_dates:
                session_dates = set(r[0] for r in db.query(ClassSession.date).filter(ClassSession.date >= s, ClassSession.date <= e, ClassSession.ended_at != None, ClassSession.is_deleted == False).all())
                # Filter session_dates by program if filter present – already applied to total_days query, so use same filter for holiday intersection logic?
                # For global (no program_id), intersection is with all session dates
                overlapping = len(session_dates.intersection(holiday_dates))
                if overlapping:
                    total_days = max(0, total_days - overlapping)
                elif program_id is None:
                    # Global view: subtract holidays that fall within range even if not exactly matching session date – fallback to distinct count capped
                    total_days = max(0, total_days - min(len(holiday_dates), total_days))
        except Exception:
            pass
        if total_days == 0:
            return []

        # Get all students in scope (including zero-record) - not just those with AttendanceRecord
        student_q = db.query(User).join(UserRole, UserRole.user_id == User.id).join(Role, Role.id == UserRole.role_id).filter(Role.name == "student", UserRole.is_deleted == False, User.is_deleted == False)
        if teacher_id:
            teacher_filter = self._teacher_user_filter(teacher_id, program_id, semester_id, db)
            if teacher_filter is False:
                return []
            if teacher_filter is not None:
                student_q = student_q.filter(teacher_filter)
            # subject not on User, ignore for student scope
        else:
            if program_id:
                student_q = student_q.filter(User.program_id == program_id)
            if semester_id:
                student_q = student_q.filter(User.semester_id == semester_id)
        students = student_q.all()
        if not students:
            return []
        # Build record map for students in range
        rec_q = db.query(AttendanceRecord.user_id, AttendanceRecord.status).filter(AttendanceRecord.date >= s, AttendanceRecord.date <= e, AttendanceRecord.is_deleted == False)
        if teacher_id:
            triples = self._teacher_session_filter(teacher_id, program_id, semester_id, subject_id, db)
            if triples is False:
                # teacher not assigned to requested filter
                from collections import defaultdict
                record_map: Dict[UUID, Dict[str, int]] = defaultdict(lambda: {"present": 0, "late": 0, "absent": 0})
                result = []
                for stu in students:
                    result.append({"user_id": str(stu.id), "user_name": stu.full_name or stu.username, "total_days": total_days, "present": 0, "late": 0, "absent": total_days, "percentage": 0.0})
                result.sort(key=lambda x: x["percentage"])
                return result[:limit] if limit else result
            if triples is not None:
                rec_q = rec_q.join(User, User.id == AttendanceRecord.user_id)
                rec_q = rec_q.filter(or_(*[and_(User.program_id == p, User.semester_id == s, AttendanceRecord.subject_id == subj) for p, s, subj in triples]))
            else:
                if subject_id:
                    rec_q = rec_q.filter(AttendanceRecord.subject_id == subject_id)
        else:
            if subject_id:
                rec_q = rec_q.filter(AttendanceRecord.subject_id == subject_id)
            if program_id or semester_id:
                rec_q = rec_q.join(User, User.id == AttendanceRecord.user_id)
                if program_id:
                    rec_q = rec_q.filter(User.program_id == program_id)
                if semester_id:
                    rec_q = rec_q.filter(User.semester_id == semester_id)
        from collections import defaultdict
        # Need is_excused to handle excused=exclude benefit
        rec_q_excused = db.query(AttendanceRecord.user_id, AttendanceRecord.status, AttendanceRecord.is_excused).filter(AttendanceRecord.date >= s, AttendanceRecord.date <= e, AttendanceRecord.is_deleted == False)
        if teacher_id:
            triples = self._teacher_session_filter(teacher_id, program_id, semester_id, subject_id, db)
            if triples is False:
                record_map: Dict[UUID, Dict[str, int]] = defaultdict(lambda: {"present": 0, "late": 0, "absent": 0, "excused": 0})
                result = []
                for stu in students:
                    result.append({"user_id": str(stu.id), "user_name": stu.full_name or stu.username, "total_days": total_days, "present": 0, "late": 0, "absent": total_days, "percentage": 0.0})
                result.sort(key=lambda x: x["percentage"])
                return result[:limit] if limit else result
            if triples is not None:
                rec_q_excused = rec_q_excused.join(User, User.id == AttendanceRecord.user_id)
                rec_q_excused = rec_q_excused.filter(or_(*[and_(User.program_id == p, User.semester_id == s, AttendanceRecord.subject_id == subj) for p, s, subj in triples]))
            else:
                if subject_id:
                    rec_q_excused = rec_q_excused.filter(AttendanceRecord.subject_id == subject_id)
        else:
            if subject_id:
                rec_q_excused = rec_q_excused.filter(AttendanceRecord.subject_id == subject_id)
            if program_id or semester_id:
                rec_q_excused = rec_q_excused.join(User, User.id == AttendanceRecord.user_id)
                if program_id:
                    rec_q_excused = rec_q_excused.filter(User.program_id == program_id)
                if semester_id:
                    rec_q_excused = rec_q_excused.filter(User.semester_id == semester_id)
        record_map: Dict[UUID, Dict[str, int]] = defaultdict(lambda: {"present": 0, "late": 0, "absent": 0, "excused": 0})
        for uid, status, is_exc in rec_q_excused.all():
            st = (status or "").lower()
            if is_exc:
                record_map[uid]["excused"] += 1
            elif st in ("present", "late", "absent"):
                record_map[uid][st] += 1

        result = []
        for stu in students:
            uid = stu.id
            counts = record_map.get(uid, {"present": 0, "late": 0, "absent": 0, "excused": 0})
            present = counts["present"]
            late = counts["late"]
            excused = counts["excused"]
            # excused = exclude from denominator (not present, but benefit)
            if total_days > 0:
                effective_total = max(0, total_days - excused)
                absent = max(0, effective_total - present - late)
                total = effective_total if effective_total > 0 else total_days
                pct = round(((present + late) / effective_total * 100) if effective_total else 0, 1) if effective_total else 0
            else:
                absent = counts["absent"]
                total = present + late + absent + excused
                pct = round(((present + late) / total * 100) if total else 0, 1) if total else 0
            result.append({"user_id": str(uid), "user_name": stu.full_name or stu.username, "total_days": total, "present": present, "late": late, "absent": absent, "excused": excused, "percentage": pct})
        # Sort by percentage ascending (lowest first) for at-risk, then limit
        result.sort(key=lambda x: x["percentage"])
        if limit:
            result = result[:limit]
        return result

    def get_summary(self, db: Session, program_id: Optional[UUID] = None, semester_id: Optional[UUID] = None, subject_id: Optional[UUID] = None, start_date: Optional[date] = None, end_date: Optional[date] = None) -> Dict[str, Any]:
        total_students = self._count_students(db, program_id, semester_id)
        total_roles = db.query(func.count(Role.id)).filter(Role.is_deleted == False).scalar() or 0
        total_enrolled = self._count_enrolled(db, program_id, semester_id)
        today_present, today_late, today_absent, today_total, today_records = self._get_today_counts(db, program_id, semester_id, subject_id)
        attendance_pct = round(((today_present + today_late) / total_students * 100) if total_students else 0, 2) if total_students else None
        # recent 5
        recent_attendance = []
        try:
            # Use filtered recent
            q = db.query(AttendanceRecord).filter(AttendanceRecord.is_deleted == False)
            if subject_id:
                q = q.filter(AttendanceRecord.subject_id == subject_id)
            if program_id or semester_id:
                q = q.join(User, AttendanceRecord.user_id == User.id)
                if program_id:
                    q = q.filter(User.program_id == program_id)
                if semester_id:
                    q = q.filter(User.semester_id == semester_id)
            q = q.order_by(AttendanceRecord.created_at.desc()).limit(5)
            for r in q.all():
                resp = AttendanceMapper.to_response(r)
                recent_attendance.append({"id": str(resp.id), "user_name": resp.user_name or str(resp.user_id)[:8], "status": resp.status, "timestamp": f"{resp.date}T{resp.time}"})
        except Exception:
            recent_attendance = []
        attendance_by_day = self._get_attendance_by_day(db, program_id, semester_id, subject_id, start_date, end_date)
        subject_breakdown = self._get_subject_breakdown(db, program_id, semester_id, start_date, end_date)
        # at-risk bottom 5
        ranking = self._get_student_ranking(db, program_id, semester_id, subject_id, start_date, end_date, limit=5)
        at_risk = [r for r in ranking if r["percentage"] is not None and r["percentage"] < 75][:5]
        return DashboardSummaryDto(total_students=total_students, total_enrolled_faces=total_enrolled, total_roles=total_roles, today_present=today_present, today_absent=today_absent, today_late=today_late, today_total=today_total, attendance_percentage=attendance_pct, recent_attendance=recent_attendance, attendance_by_day=attendance_by_day, subject_breakdown=subject_breakdown, at_risk_students=at_risk).model_dump()

    def get_admin_overview(self, db: Session) -> Dict[str, Any]:
        # System overview for admin - no student performance analytics, just counts
        total_students = db.query(func.count(User.id)).join(UserRole, UserRole.user_id == User.id).join(Role, Role.id == UserRole.role_id).filter(Role.name == "student", UserRole.is_deleted == False, User.is_deleted == False).scalar() or 0
        total_teachers = db.query(func.count(User.id)).join(UserRole, UserRole.user_id == User.id).join(Role, Role.id == UserRole.role_id).filter(Role.name == "teacher", UserRole.is_deleted == False, User.is_deleted == False).scalar() or 0
        total_roles = db.query(func.count(Role.id)).filter(Role.is_deleted == False).scalar() or 0
        total_programs = db.query(func.count().label("c")).select_from(db.query(User).subquery()).scalar() or 0
        # Use direct counts
        from app.modules.program.Program import Program
        from app.modules.semester.Semester import Semester
        total_programs = db.query(func.count(Program.id)).filter(Program.is_deleted == False).scalar() or 0
        total_semesters = db.query(func.count(Semester.id)).filter(Semester.is_deleted == False).scalar() or 0
        total_subjects = db.query(func.count(Subject.id)).filter(Subject.is_deleted == False).scalar() or 0
        total_enrolled = self._encoding_repo.count(db)
        total_sessions = db.query(func.count(ClassSession.id)).filter(ClassSession.is_deleted == False).scalar() or 0
        return {"total_students": total_students, "total_teachers": total_teachers, "total_roles": total_roles, "total_programs": total_programs, "total_semesters": total_semesters, "total_subjects": total_subjects, "total_enrolled_faces": total_enrolled, "total_sessions": total_sessions}

    def get_teacher_summary(self, db: Session, teacher_id: UUID, program_id: Optional[UUID] = None, semester_id: Optional[UUID] = None, subject_id: Optional[UUID] = None, start_date: Optional[date] = None, end_date: Optional[date] = None) -> Dict[str, Any]:
        # If filters provided, validate they are within teacher's assignments
        assignments = self._assignment_repo.get_by_teacher(db, teacher_id)
        if not assignments:
            return TeacherDashboardSummaryDto(total_students=0, total_enrolled_faces=0, today_present=0, today_absent=0, today_late=0, today_total=0, attendance_percentage=None, recent_attendance=[], attendance_by_day=[], subject_breakdown=[], at_risk_students=[]).model_dump()
        # If specific program/semester/subject requested, verify assignment exists
        if program_id or semester_id or subject_id:
            # Filter assignments to requested
            matched = [a for a in assignments if (not program_id or a.program_id == program_id) and (not semester_id or a.semester_id == semester_id) and (not subject_id or a.subject_id == subject_id)]
            if not matched:
                # Requested scope not assigned
                return TeacherDashboardSummaryDto(total_students=0, total_enrolled_faces=0, today_present=0, today_absent=0, today_late=0, today_total=0, attendance_percentage=None, recent_attendance=[], attendance_by_day=[], subject_breakdown=[], at_risk_students=[]).model_dump()
        total_students = self._count_students(db, program_id, semester_id, teacher_id)
        total_enrolled = self._count_enrolled(db, program_id, semester_id, teacher_id)
        today_present, today_late, today_absent, today_total, _ = self._get_today_counts(db, program_id, semester_id, subject_id, teacher_id)
        pct = round(((today_present + today_late) / total_students * 100) if total_students else 0, 2) if total_students else None
        # recent filtered - teacher sees only assigned triples
        recent_attendance = []
        try:
            triples = self._teacher_session_filter(teacher_id, program_id, semester_id, subject_id, db)
            if triples is False:
                recent_attendance = []
            else:
                q = db.query(AttendanceRecord).join(User, AttendanceRecord.user_id == User.id).filter(AttendanceRecord.is_deleted == False, User.is_deleted == False)
                if triples is not None:
                    q = q.filter(or_(*[and_(User.program_id == p, User.semester_id == s, AttendanceRecord.subject_id == subj) for p, s, subj in triples]))
                else:
                    if subject_id:
                        q = q.filter(AttendanceRecord.subject_id == subject_id)
                q = q.order_by(AttendanceRecord.created_at.desc()).limit(5)
                for r in q.all():
                    resp = AttendanceMapper.to_response(r)
                    recent_attendance.append({"id": str(resp.id), "user_name": resp.user_name or str(resp.user_id)[:8], "status": resp.status, "timestamp": f"{resp.date}T{resp.time}"})
        except Exception:
            recent_attendance = []
        attendance_by_day = self._get_attendance_by_day(db, program_id, semester_id, subject_id, start_date, end_date, teacher_id)
        subject_breakdown = self._get_subject_breakdown(db, program_id, semester_id, start_date, end_date, teacher_id)
        ranking = self._get_student_ranking(db, program_id, semester_id, subject_id, start_date, end_date, teacher_id, limit=5)
        at_risk = [r for r in ranking if r["percentage"] is not None and r["percentage"] < 75][:5]
        return TeacherDashboardSummaryDto(total_students=total_students, total_enrolled_faces=total_enrolled, today_present=today_present, today_absent=today_absent, today_late=today_late, today_total=today_total, attendance_percentage=pct, recent_attendance=recent_attendance, attendance_by_day=attendance_by_day, subject_breakdown=subject_breakdown, at_risk_students=at_risk).model_dump()

    def get_student_summary(self, db: Session, student_id: UUID, start_date: Optional[date] = None, end_date: Optional[date] = None) -> Dict[str, Any]:
        s, e = self._resolve_range(start_date, end_date)
        total_classes = db.query(func.count(AttendanceRecord.id)).filter(AttendanceRecord.user_id == student_id, AttendanceRecord.is_deleted == False, AttendanceRecord.date >= s, AttendanceRecord.date <= e).scalar() or 0
        present = db.query(func.count(AttendanceRecord.id)).filter(AttendanceRecord.user_id == student_id, AttendanceRecord.status == "present", AttendanceRecord.is_deleted == False, AttendanceRecord.date >= s, AttendanceRecord.date <= e).scalar() or 0
        late = db.query(func.count(AttendanceRecord.id)).filter(AttendanceRecord.user_id == student_id, AttendanceRecord.status == "late", AttendanceRecord.is_deleted == False, AttendanceRecord.date >= s, AttendanceRecord.date <= e).scalar() or 0
        absent = db.query(func.count(AttendanceRecord.id)).filter(AttendanceRecord.user_id == student_id, AttendanceRecord.status == "absent", AttendanceRecord.is_deleted == False, AttendanceRecord.date >= s, AttendanceRecord.date <= e).scalar() or 0
        # If no explicit absent records but sessions exist, derive? For student summary we show records based, but also compute session-based total if program/semester known
        user = db.query(User).filter(User.id == student_id).first()
        session_total = None
        if user and user.program_id and user.semester_id:
            # Try to find a subject? Use no subject filter for total_days via sum of ended sessions across all subjects? Instead use total_classes as denominator for now
            pass
        attendance_pct = round(((present + late) / total_classes * 100) if total_classes else 0, 2) if total_classes else None
        # recent
        recent_records = db.query(AttendanceRecord).filter(AttendanceRecord.user_id == student_id, AttendanceRecord.is_deleted == False).order_by(AttendanceRecord.date.desc(), AttendanceRecord.created_at.desc()).limit(5).all()
        recent_attendance = []
        for r in recent_records:
            resp = AttendanceMapper.to_response(r)
            recent_attendance.append({"id": str(resp.id), "user_name": resp.user_name or str(resp.user_id)[:8], "status": resp.status, "timestamp": f"{resp.date}T{resp.time}"})
        attendance_by_day = self._get_attendance_by_day(db, None, None, None, s, e)
        # Filter to student's own counts per day
        # Override with student's own daily counts
        q = db.query(AttendanceRecord.date.label("d"), func.count(AttendanceRecord.id).label("total"), func.sum(case((AttendanceRecord.status == "present", 1), else_=0)).label("present"), func.sum(case((AttendanceRecord.status == "late", 1), else_=0)).label("late"), func.sum(case((AttendanceRecord.status == "absent", 1), else_=0)).label("absent")).filter(AttendanceRecord.user_id == student_id, AttendanceRecord.date >= s, AttendanceRecord.date <= e, AttendanceRecord.is_deleted == False).group_by(AttendanceRecord.date).order_by(AttendanceRecord.date)
        rows = {r.d: r for r in q.all()}
        student_by_day = []
        cur = s
        while cur <= e:
            r = rows.get(cur)
            if r:
                total = int(r.total or 0); present_d = int(r.present or 0); late_d = int(r.late or 0); absent_d = int(r.absent or 0)
            else:
                total = present_d = late_d = absent_d = 0
            pct = round(((present_d + late_d) / total * 100) if total else 0, 1) if total else 0
            student_by_day.append({"date": cur.isoformat(), "present": present_d, "late": late_d, "absent": absent_d, "total": total, "percentage": pct if total else None})
            cur += timedelta(days=1)
        return StudentDashboardSummaryDto(total_classes=total_classes, present=present, late=late, absent=absent, attendance_percentage=attendance_pct, recent_attendance=recent_attendance, attendance_by_day=student_by_day).model_dump()

    def get_trends(self, db: Session, program_id: Optional[UUID] = None, semester_id: Optional[UUID] = None, subject_id: Optional[UUID] = None, start_date: Optional[date] = None, end_date: Optional[date] = None, teacher_id: Optional[UUID] = None) -> List[Dict[str, Any]]:
        return self._get_attendance_by_day(db, program_id, semester_id, subject_id, start_date, end_date, teacher_id)

    def get_subject_breakdown(self, db: Session, program_id: Optional[UUID] = None, semester_id: Optional[UUID] = None, start_date: Optional[date] = None, end_date: Optional[date] = None, teacher_id: Optional[UUID] = None) -> List[Dict[str, Any]]:
        return self._get_subject_breakdown(db, program_id, semester_id, start_date, end_date, teacher_id)

    def get_student_ranking(self, db: Session, program_id: Optional[UUID] = None, semester_id: Optional[UUID] = None, subject_id: Optional[UUID] = None, start_date: Optional[date] = None, end_date: Optional[date] = None, teacher_id: Optional[UUID] = None, limit: int = 20) -> List[Dict[str, Any]]:
        return self._get_student_ranking(db, program_id, semester_id, subject_id, start_date, end_date, teacher_id, limit)

    # --- ML from scratch (logistic) ---
    def train_at_risk_model(self, db: Session, program_id: Optional[UUID] = None, semester_id: Optional[UUID] = None, subject_id: Optional[UUID] = None, start_date: Optional[date] = None, end_date: Optional[date] = None) -> Dict[str, Any]:
        from app.modules.dashboard.ml.features import build_features
        from app.modules.dashboard.ml.scratch_logistic import train, evaluate
        from app.modules.dashboard.ml.model_store import save_model
        import numpy as np
        X, y, meta = build_features(db, program_id, semester_id, subject_id, start_date, end_date)
        if X.shape[0] == 0:
            return {"trained": False, "message": "No data (no sessions or students) in range", "samples": 0}
        # y is 1 for <75 else 0 ; ensure both classes present else cannot train
        if len(np.unique(y)) < 2:
            # All samples same class (e.g., all at-risk when low attendance). Add synthetic opposite with correct high attendance safe sample
            if y[0] == 1:
                # all at-risk -> add safe synthetic with perfect attendance
                X = np.vstack([X, [[1.0, 0.0]]])
                y = np.append(y, 0)
            else:
                # all safe -> add at-risk synthetic with 0 attendance
                X = np.vstack([X, [[0.0, 0.0]]])
                y = np.append(y, 1)
        theta, costs = train(X, y, lr=0.5, epochs=1000)
        y_pred = (1 / (1 + np.exp(- (np.hstack([np.ones((X.shape[0],1)), X]).dot(theta)))) >= 0.5).astype(int)
        metrics = evaluate(y, y_pred)
        save_model(theta, {"costs": costs[-5:], "metrics": metrics, "feature_names": ["bias", "attendance_rate", "late_rate"], "samples": int(X.shape[0])})
        return {"trained": True, "theta": theta.tolist(), "cost": costs[-1], "metrics": metrics, "samples": int(X.shape[0])}

    def predict_at_risk(self, db: Session, program_id: Optional[UUID] = None, semester_id: Optional[UUID] = None, subject_id: Optional[UUID] = None, start_date: Optional[date] = None, end_date: Optional[date] = None, teacher_id: Optional[UUID] = None) -> List[Dict[str, Any]]:
        from app.modules.dashboard.ml.features import build_features
        from app.modules.dashboard.ml.scratch_logistic import predict_proba
        from app.modules.dashboard.ml.model_store import load_model
        import numpy as np
        X, y, meta = build_features(db, program_id, semester_id, subject_id, start_date, end_date, teacher_id)
        if X.shape[0] == 0:
            return []
        model = load_model()
        if model is None:
            # Auto-train if no model
            self.train_at_risk_model(db, program_id, semester_id, subject_id, start_date, end_date)
            model = load_model()
            if model is None:
                return []
        theta = np.array(model["theta"])
        # Filter meta to students in scope (already)
        # Predict
        probs = predict_proba(X, theta)
        result = []
        for m, p in zip(meta, probs):
            result.append({**m, "risk_score": round(float(p), 3), "risk_label": "at-risk" if p >= 0.5 else "safe"})
        # Sort by risk_score desc
        result.sort(key=lambda x: x["risk_score"], reverse=True)
        return result
