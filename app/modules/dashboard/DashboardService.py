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

    def _get_filter_labels(self, db: Session, program_id: Optional[UUID], semester_id: Optional[UUID], subject_id: Optional[UUID]):
        prog_name = sem_name = subj_name = None
        if program_id:
            try:
                from app.modules.program.ProgramRepository import ProgramRepository
                prog = ProgramRepository().get_by_id(db, program_id)
                prog_name = prog.name if prog else str(program_id)[:8]
            except Exception:
                prog_name = str(program_id)[:8]
        if semester_id:
            try:
                from app.modules.semester.SemesterRepository import SemesterRepository
                sem = SemesterRepository().get_by_id(db, semester_id)
                sem_name = sem.name if sem else str(semester_id)[:8]
            except Exception:
                sem_name = str(semester_id)[:8]
        if subject_id:
            try:
                subj = db.query(Subject).filter(Subject.id == subject_id).first()
                subj_name = subj.name if subj else str(subject_id)[:8]
            except Exception:
                subj_name = str(subject_id)[:8]
        return prog_name or "All", sem_name or "All", subj_name or "All"

    def _chart_trends_png(self, trends: List[Dict[str, Any]]) -> Optional[bytes]:
        try:
            import matplotlib
            matplotlib.use('Agg')
            import matplotlib.pyplot as plt
            import io
            if not trends:
                return None
            dates = [t["date"] for t in trends]
            present = [t["present"] for t in trends]
            late = [t["late"] for t in trends]
            absent = [t["absent"] for t in trends]
            fig, ax = plt.subplots(figsize=(10, 3))
            ax.plot(dates, present, label="Present", color="#10b981", linewidth=2)
            ax.plot(dates, late, label="Late", color="#f59e0b", linewidth=2)
            ax.plot(dates, absent, label="Absent", color="#ef4444", linewidth=2)
            ax.set_xlabel("Date")
            ax.set_ylabel("Count")
            ax.legend()
            ax.grid(True, alpha=0.3)
            plt.xticks(rotation=30, fontsize=8)
            plt.tight_layout()
            buf = io.BytesIO()
            plt.savefig(buf, format='png', dpi=100)
            plt.close(fig)
            buf.seek(0)
            return buf.getvalue()
        except Exception:
            return None

    def _chart_subjects_png(self, subjects: List[Dict[str, Any]]) -> Optional[bytes]:
        try:
            import matplotlib
            matplotlib.use('Agg')
            import matplotlib.pyplot as plt
            import io
            if not subjects:
                return None
            names = [s["subject_name"] for s in subjects]
            present = [s["present"] for s in subjects]
            late = [s["late"] for s in subjects]
            absent = [s["absent"] for s in subjects]
            x = range(len(names))
            fig, ax = plt.subplots(figsize=(10, 3))
            width = 0.6
            ax.bar(x, present, width, label="Present", color="#10b981")
            ax.bar(x, late, width, bottom=present, label="Late", color="#f59e0b")
            # absent stacked
            bottom2 = [p+l for p,l in zip(present, late)]
            ax.bar(x, absent, width, bottom=bottom2, label="Absent", color="#ef4444")
            ax.set_xticks(x)
            ax.set_xticklabels(names, rotation=20, ha='right', fontsize=8)
            ax.set_ylabel("Count")
            ax.legend()
            plt.tight_layout()
            buf = io.BytesIO()
            plt.savefig(buf, format='png', dpi=100)
            plt.close(fig)
            buf.seek(0)
            return buf.getvalue()
        except Exception:
            return None

    def export_xlsx(self, db: Session, program_id: Optional[UUID] = None, semester_id: Optional[UUID] = None, subject_id: Optional[UUID] = None, start_date: Optional[date] = None, end_date: Optional[date] = None, teacher_id: Optional[UUID] = None, limit: int = 100, include_charts: bool = True) -> bytes:
        import io
        from openpyxl import Workbook
        from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
        from openpyxl.utils import get_column_letter
        s, e = self._resolve_range(start_date, end_date)
        # Fetch data with teacher scope
        trends = self._get_attendance_by_day(db, program_id, semester_id, subject_id, s, e, teacher_id)
        subjects = self._get_subject_breakdown(db, program_id, semester_id, s, e, teacher_id)
        ranking = self._get_student_ranking(db, program_id, semester_id, subject_id, s, e, teacher_id, limit if limit <= 500 else 500)
        # Summary KPI
        total_students = self._count_students(db, program_id, semester_id, teacher_id)
        today_present, today_late, today_absent, today_total, _ = self._get_today_counts(db, program_id, semester_id, subject_id, teacher_id)
        prog_lbl, sem_lbl, subj_lbl = self._get_filter_labels(db, program_id, semester_id, subject_id)

        wb = Workbook()
        # Styles
        header_fill = PatternFill(start_color="4F46E5", end_color="4F46E5", fill_type="solid")
        header_font = Font(color="FFFFFF", bold=True, size=10)
        title_font = Font(color="4F46E5", bold=True, size=14)
        thin_border = Border(left=Side(style='thin', color='CBD5E1'), right=Side(style='thin', color='CBD5E1'), top=Side(style='thin', color='CBD5E1'), bottom=Side(style='thin', color='CBD5E1'))

        # Sheet1 Summary
        ws = wb.active
        ws.title = "Summary"
        ws['A1'] = "AttendAI — Dashboard Export"
        ws['A1'].font = title_font
        ws['A2'] = f"Filters: Program={prog_lbl} | Semester={sem_lbl} | Subject={subj_lbl} | Date={s} to {e} | Limit={limit} | Generated {date.today()}"
        ws['A2'].font = Font(color="475569", size=9, italic=True)
        ws['A4'] = "KPI"
        ws['B4'] = "Value"
        for c in ['A4','B4']:
            ws[c].fill = header_fill
            ws[c].font = header_font
            ws[c].alignment = Alignment(horizontal='center')
            ws[c].border = thin_border
        kpis = [
            ("Total Students", total_students),
            ("Present Today", today_present),
            ("Late Today", today_late),
            ("Absent Today", today_absent),
            ("Today Total", today_total),
        ]
        for i, (k,v) in enumerate(kpis, start=5):
            ws[f'A{i}'] = k
            ws[f'B{i}'] = v
            ws[f'A{i}'].border = thin_border
            ws[f'B{i}'].border = thin_border
            ws[f'B{i}'].alignment = Alignment(horizontal='center')
        ws.column_dimensions['A'].width = 22
        ws.column_dimensions['B'].width = 16
        ws.freeze_panes = 'A5'

        # Sheet2 Trends
        ws2 = wb.create_sheet(title="Trends")
        headers = ["Date","Present","Late","Absent","Total","%"]
        for col, h in enumerate(headers, start=1):
            c = ws2.cell(row=1, column=col, value=h)
            c.fill = header_fill
            c.font = header_font
            c.alignment = Alignment(horizontal='center')
            c.border = thin_border
        for r, t in enumerate(trends, start=2):
            row = [t["date"], t["present"], t["late"], t["absent"], t["total"], t["percentage"]]
            for col, val in enumerate(row, start=1):
                c = ws2.cell(row=r, column=col, value=val)
                c.border = thin_border
                c.alignment = Alignment(horizontal='center', vertical='center')
                if col == 6 and isinstance(val, (int,float)) and val is not None and val < 75:
                    c.fill = PatternFill(start_color="FEE2E2", end_color="FEE2E2", fill_type="solid")
        for col in range(1,7):
            ws2.column_dimensions[get_column_letter(col)].width = 14
        ws2.auto_filter.ref = f"A1:F{len(trends)+1}"
        ws2.freeze_panes = 'A2'
        temp_images = []  # for cleanup after wb.save
        if include_charts and trends:
            png = self._chart_trends_png(trends)
            if png:
                try:
                    from openpyxl.drawing.image import Image as XLImage
                    import tempfile, os
                    with tempfile.NamedTemporaryFile(delete=False, suffix='.png') as tmp:
                        tmp.write(png)
                        tmp_path = tmp.name
                    temp_images.append(tmp_path)
                    img = XLImage(tmp_path)
                    img.width = 800
                    img.height = 240
                    ws2.add_image(img, f"A{len(trends)+4}")
                except Exception:
                    pass

        # Sheet3 Subjects
        ws3 = wb.create_sheet(title="Subjects")
        headers3 = ["Subject","Total","Present","Late","Absent","%"]
        for col, h in enumerate(headers3, start=1):
            c = ws3.cell(row=1, column=col, value=h)
            c.fill = header_fill
            c.font = header_font
            c.alignment = Alignment(horizontal='center')
            c.border = thin_border
        for r, sdata in enumerate(subjects, start=2):
            row = [sdata["subject_name"], sdata["total"], sdata["present"], sdata["late"], sdata["absent"], sdata["percentage"]]
            for col, val in enumerate(row, start=1):
                c = ws3.cell(row=r, column=col, value=val)
                c.border = thin_border
                c.alignment = Alignment(horizontal='center')
        for col in range(1,7):
            ws3.column_dimensions[get_column_letter(col)].width = 16
        ws3.auto_filter.ref = f"A1:F{len(subjects)+1}" if subjects else "A1:F1"
        ws3.freeze_panes = 'A2'
        if include_charts and subjects:
            png2 = self._chart_subjects_png(subjects)
            if png2:
                try:
                    from openpyxl.drawing.image import Image as XLImage
                    import tempfile
                    with tempfile.NamedTemporaryFile(delete=False, suffix='.png') as tmp:
                        tmp.write(png2)
                        tmp_path = tmp.name
                    temp_images.append(tmp_path)
                    img2 = XLImage(tmp_path)
                    img2.width = 800
                    img2.height = 240
                    ws3.add_image(img2, f"A{len(subjects)+4}")
                except Exception:
                    pass

        # Sheet4 Ranking
        ws4 = wb.create_sheet(title="Ranking")
        headers4 = ["Rank","Student","Total Days","Present","Late","Absent","Excused","%"]
        for col, h in enumerate(headers4, start=1):
            c = ws4.cell(row=1, column=col, value=h)
            c.fill = header_fill
            c.font = header_font
            c.alignment = Alignment(horizontal='center')
            c.border = thin_border
        for idx, r in enumerate(ranking, start=1):
            vals = [idx, r["user_name"], r["total_days"], r["present"], r["late"], r["absent"], r.get("excused",0), r["percentage"]]
            for col, val in enumerate(vals, start=1):
                c = ws4.cell(row=idx+1, column=col, value=val)
                c.border = thin_border
                c.alignment = Alignment(horizontal='center')
                if col == 8 and isinstance(val, (int,float)) and val < 75:
                    c.fill = PatternFill(start_color="FEE2E2", end_color="FEE2E2", fill_type="solid")
                    c.font = Font(color="991B1B", bold=True)
        for col, w in enumerate([6,22,12,10,10,10,10,10], start=1):
            ws4.column_dimensions[get_column_letter(col)].width = w
        ws4.auto_filter.ref = f"A1:H{len(ranking)+1}" if ranking else "A1:H1"
        ws4.freeze_panes = 'A2'
        # Print titles
        for wsx in [ws2, ws3, ws4]:
            wsx.sheet_properties.pageSetUpPr.fitToPage = True
            wsx.page_setup.fitToWidth = 1
            wsx.page_setup.fitToHeight = 0

        # Use temp file for workbook save to avoid Windows BytesIO + images bug (openpyxl fails with two images via BytesIO)
        import tempfile, os
        with tempfile.NamedTemporaryFile(delete=False, suffix='.xlsx') as tmp_xlsx:
            tmp_xlsx_path = tmp_xlsx.name
        try:
            wb.save(tmp_xlsx_path)
            with open(tmp_xlsx_path, 'rb') as f:
                data = f.read()
        finally:
            try:
                if os.path.exists(tmp_xlsx_path):
                    os.remove(tmp_xlsx_path)
            except Exception:
                pass
            for p in temp_images:
                try:
                    if os.path.exists(p):
                        os.remove(p)
                except Exception:
                    pass
        return data

    def export_pdf(self, db: Session, program_id: Optional[UUID] = None, semester_id: Optional[UUID] = None, subject_id: Optional[UUID] = None, start_date: Optional[date] = None, end_date: Optional[date] = None, teacher_id: Optional[UUID] = None, limit: int = 100, include_charts: bool = True) -> bytes:
        import io
        s, e = self._resolve_range(start_date, end_date)
        trends = self._get_attendance_by_day(db, program_id, semester_id, subject_id, s, e, teacher_id)
        subjects = self._get_subject_breakdown(db, program_id, semester_id, s, e, teacher_id)
        ranking = self._get_student_ranking(db, program_id, semester_id, subject_id, s, e, teacher_id, limit if limit <= 500 else 500)
        total_students = self._count_students(db, program_id, semester_id, teacher_id)
        today_present, today_late, today_absent, today_total, _ = self._get_today_counts(db, program_id, semester_id, subject_id, teacher_id)
        prog_lbl, sem_lbl, subj_lbl = self._get_filter_labels(db, program_id, semester_id, subject_id)

        from reportlab.lib.pagesizes import A4
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.lib.units import mm
        from reportlab.lib.colors import HexColor, white
        from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image as RLImage, PageBreak
        from reportlab.lib.enums import TA_CENTER, TA_LEFT

        buf = io.BytesIO()
        doc = SimpleDocTemplate(buf, pagesize=A4, leftMargin=14*mm, rightMargin=14*mm, topMargin=12*mm, bottomMargin=12*mm, title="AttendAI Dashboard Export", author="AttendAI")
        styles = getSampleStyleSheet()
        title_style = ParagraphStyle('TitleCustom', parent=styles['Heading1'], fontSize=16, textColor=HexColor("#4f46e5"), alignment=TA_CENTER, spaceAfter=2*mm)
        subtitle_style = ParagraphStyle('Sub', parent=styles['Normal'], fontSize=8, textColor=HexColor("#475569"), alignment=TA_CENTER, spaceAfter=4*mm)
        h2 = ParagraphStyle('H2', parent=styles['Heading2'], fontSize=12, textColor=HexColor("#0f172a"), spaceBefore=6*mm, spaceAfter=3*mm)
        small = ParagraphStyle('Small', parent=styles['Normal'], fontSize=8, textColor=HexColor("#475569"))

        story = []
        story.append(Paragraph("AttendAI — Dashboard Export", title_style))
        story.append(Paragraph(f"Filters: Program={prog_lbl} | Semester={sem_lbl} | Subject={subj_lbl} | Date={s} to {e} | Limit={limit} | Generated {date.today()}", subtitle_style))

        # KPI Table
        story.append(Paragraph("Summary KPIs", h2))
        kpi_data = [["Metric","Value"],["Total Students", str(total_students)], ["Present Today", str(today_present)], ["Late Today", str(today_late)], ["Absent Today", str(today_absent)], ["Today Total", str(today_total)]]
        t = Table(kpi_data, colWidths=[60*mm, 40*mm])
        t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0), HexColor("#4f46e5")),('TEXTCOLOR',(0,0),(-1,0), white),('ALIGN',(0,0),(-1,-1),'CENTER'),('FONTNAME',(0,0),(-1,0),'Helvetica-Bold'),('FONTSIZE',(0,0),(-1,-1), 9),('GRID',(0,0),(-1,-1), 0.5, HexColor("#cbd5e1")),('ROWBACKGROUNDS',(0,1),(-1,-1), [white, HexColor("#f1f5f9")])]))
        story.append(t)

        # Trends
        story.append(Paragraph("Attendance Trends (by day)", h2))
        if trends:
            if include_charts:
                png = self._chart_trends_png(trends)
                if png:
                    img = RLImage(io.BytesIO(png), width=170*mm, height=50*mm)
                    story.append(img)
            # Table truncated to 30 rows for PDF
            data = [["Date","Present","Late","Absent","Total","%"]] + [[str(t["date"]), str(t["present"]), str(t["late"]), str(t["absent"]), str(t["total"]), str(t["percentage"] if t["percentage"] is not None else "-")] for t in trends[:30]]
            tt = Table(data, colWidths=[30*mm,20*mm,20*mm,20*mm,20*mm,20*mm])
            tt.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0), HexColor("#4f46e5")),('TEXTCOLOR',(0,0),(-1,0), white),('ALIGN',(0,0),(-1,-1),'CENTER'),('FONTSIZE',(0,0),(-1,-1),7),('GRID',(0,0),(-1,-1),0.5,HexColor("#cbd5e1")),('ROWBACKGROUNDS',(0,1),(-1,-1),[white,HexColor("#f8fafc")])]))
            story.append(Spacer(1,3*mm))
            story.append(tt)
            if len(trends) > 30:
                story.append(Paragraph(f"... and {len(trends)-30} more days (see Excel for full)", small))
        else:
            story.append(Paragraph("No trend data for selected filters.", small))

        # Subject breakdown
        story.append(Paragraph("Subject Breakdown", h2))
        if subjects:
            if include_charts:
                png2 = self._chart_subjects_png(subjects)
                if png2:
                    img2 = RLImage(io.BytesIO(png2), width=170*mm, height=50*mm)
                    story.append(img2)
            data2 = [["Subject","Total","Present","Late","Absent","%"]] + [[s["subject_name"], str(s["total"]), str(s["present"]), str(s["late"]), str(s["absent"]), str(s["percentage"])] for s in subjects]
            t2 = Table(data2, colWidths=[45*mm,20*mm,20*mm,20*mm,20*mm,20*mm])
            t2.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0), HexColor("#4f46e5")),('TEXTCOLOR',(0,0),(-1,0), white),('ALIGN',(0,0),(-1,-1),'CENTER'),('FONTSIZE',(0,0),(-1,-1),7),('GRID',(0,0),(-1,-1),0.5,HexColor("#cbd5e1"))]))
            story.append(Spacer(1,3*mm))
            story.append(t2)
        else:
            story.append(Paragraph("No subject data.", small))

        # Ranking
        story.append(Paragraph(f"Student Ranking (Top {len(ranking)})", h2))
        if ranking:
            hdr = ["Rank","Student","Total","Present","Late","Absent","Excused","%"]
            rows = []
            for idx, r in enumerate(ranking, start=1):
                rows.append([str(idx), r["user_name"], str(r["total_days"]), str(r["present"]), str(r["late"]), str(r["absent"]), str(r.get("excused",0)), str(r["percentage"])])
            data3 = [hdr] + rows
            colWs = [14*mm,45*mm,18*mm,18*mm,18*mm,18*mm,18*mm,14*mm]
            t3 = Table(data3, colWidths=colWs, repeatRows=1)
            style = [('BACKGROUND',(0,0),(-1,0), HexColor("#4f46e5")),('TEXTCOLOR',(0,0),(-1,0), white),('ALIGN',(0,0),(-1,-1),'CENTER'),('FONTSIZE',(0,0),(-1,-1),7),('GRID',(0,0),(-1,-1),0.5,HexColor("#cbd5e1")),('ROWBACKGROUNDS',(0,1),(-1,-1),[white,HexColor("#f8fafc")])]
            # Highlight <75
            for i, r in enumerate(ranking, start=1):
                if r["percentage"] is not None and r["percentage"] < 75:
                    style.append(('BACKGROUND', (7,i), (7,i), HexColor("#fee2e2")))
                    style.append(('TEXTCOLOR', (7,i), (7,i), HexColor("#991b1b")))
            t3.setStyle(TableStyle(style))
            story.append(t3)
        else:
            story.append(Paragraph("No ranking data — no sessions in range.", small))

        story.append(Spacer(1,6*mm))
        story.append(Paragraph(f"Generated by AttendAI on {date.today()} — secure face-recognition attendance. Filters: Program={prog_lbl}, Semester={sem_lbl}, Subject={subj_lbl}, Range={s} to {e}", ParagraphStyle('Footer', parent=small, alignment=TA_CENTER, textColor=HexColor("#94a3b8"))))

        def _footer(canvas, doc):
            canvas.saveState()
            canvas.setFont('Helvetica', 7)
            canvas.setFillColor(HexColor("#94a3b8"))
            canvas.drawCentredString(A4[0]/2, 10*mm, f"AttendAI Dashboard — Page {doc.page}")
            canvas.restoreState()
        doc.build(story, onFirstPage=_footer, onLaterPages=_footer)
        buf.seek(0)
        return buf.getvalue()
