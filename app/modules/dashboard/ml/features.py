"""
Feature builder for dashboard ML from scratch.
Uses existing dashboard logic (AttendanceRepository, ClassSession) to build X,y without sklearn.
"""
from datetime import date, timedelta
from typing import List, Tuple, Optional
from uuid import UUID
import numpy as np
from sqlalchemy.orm import Session
from sqlalchemy import func, case, or_, and_
from app.modules.attendance.AttendanceRecord import AttendanceRecord
from app.modules.auth.User import User
from app.modules.auth.UserRole import UserRole
from app.modules.auth.Role import Role
from app.modules.class_session.ClassSession import ClassSession
from app.modules.teacher_assignment.TeacherAssignment import TeacherAssignment


def build_features(
    db: Session,
    program_id: Optional[UUID] = None,
    semester_id: Optional[UUID] = None,
    subject_id: Optional[UUID] = None,
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
    teacher_id: Optional[UUID] = None,
) -> Tuple[np.ndarray, np.ndarray, List[dict]]:
    """
    Returns X (m,2) [attendance_rate, late_rate], y (m,) at-risk label, meta list of students.
    label y=1 if percentage <75 else 0 (derived from same dashboard at-risk rule, synthetic for demo).
    """
    # Resolve range default 30d
    if not start_date or not end_date:
        end = end_date or date.today()
        start = start_date or (end - timedelta(days=29))
    else:
        start, end = start_date, end_date

    # total_days via ClassSession ended - teacher sees only assigned triples
    q_total = db.query(func.count(ClassSession.id)).filter(ClassSession.date >= start, ClassSession.date <= end, ClassSession.ended_at != None, ClassSession.is_deleted == False)
    if teacher_id:
        assignments = db.query(TeacherAssignment).filter(TeacherAssignment.teacher_id == teacher_id, TeacherAssignment.is_deleted == False).all()
        if not assignments:
            return np.empty((0, 2)), np.empty((0,)), []
        # Check explicit filters against assignments
        if program_id or semester_id or subject_id:
            matched = [a for a in assignments if (not program_id or a.program_id == program_id) and (not semester_id or a.semester_id == semester_id) and (not subject_id or a.subject_id == subject_id)]
            if not matched:
                return np.empty((0, 2)), np.empty((0,)), []
        # Filter to assigned triples
        triples = set((a.program_id, a.semester_id, a.subject_id) for a in assignments)
        # If explicit filters, narrow triples to those matching filters
        if program_id or semester_id or subject_id:
            triples = set(t for t in triples if (not program_id or t[0] == program_id) and (not semester_id or t[1] == semester_id) and (not subject_id or t[2] == subject_id))
        q_total = q_total.filter(or_(*[and_(ClassSession.program_id == p, ClassSession.semester_id == s, ClassSession.subject_id == subj) for p, s, subj in triples]))
    else:
        if program_id:
            q_total = q_total.filter(ClassSession.program_id == program_id)
        if semester_id:
            q_total = q_total.filter(ClassSession.semester_id == semester_id)
        if subject_id:
            q_total = q_total.filter(ClassSession.subject_id == subject_id)
    total_days = q_total.scalar() or 0
    if total_days == 0:
        # No sessions, return empty to avoid training on empty
        return np.empty((0, 2)), np.empty((0,)), []

    # Get all students in scope - teacher sees only assigned program/semester pairs
    student_q = db.query(User).join(UserRole, UserRole.user_id == User.id).join(Role, Role.id == UserRole.role_id).filter(Role.name == "student", UserRole.is_deleted == False, User.is_deleted == False)
    if teacher_id:
        assignments = db.query(TeacherAssignment).filter(TeacherAssignment.teacher_id == teacher_id, TeacherAssignment.is_deleted == False).all()
        if not assignments:
            return np.empty((0, 2)), np.empty((0,)), []
        if program_id or semester_id:
            matched = [a for a in assignments if (not program_id or a.program_id == program_id) and (not semester_id or a.semester_id == semester_id)]
            if not matched:
                return np.empty((0, 2)), np.empty((0,)), []
        pairs = set((a.program_id, a.semester_id) for a in assignments)
        if program_id or semester_id:
            pairs = set(p for p in pairs if (not program_id or p[0] == program_id) and (not semester_id or p[1] == semester_id))
        student_q = student_q.filter(or_(*[and_(User.program_id == p, User.semester_id == s) for p, s in pairs]))
    else:
        if program_id:
            student_q = student_q.filter(User.program_id == program_id)
        if semester_id:
            student_q = student_q.filter(User.semester_id == semester_id)
    students = student_q.all()
    if not students:
        return np.empty((0, 2)), np.empty((0,)), []

    # Build record map per student in range - teacher filtered via triple
    rec_q = db.query(AttendanceRecord.user_id, AttendanceRecord.status).filter(AttendanceRecord.date >= start, AttendanceRecord.date <= end, AttendanceRecord.is_deleted == False)
    if teacher_id:
        assignments = db.query(TeacherAssignment).filter(TeacherAssignment.teacher_id == teacher_id, TeacherAssignment.is_deleted == False).all()
        triples = set((a.program_id, a.semester_id, a.subject_id) for a in assignments)
        if program_id or semester_id or subject_id:
            triples = set(t for t in triples if (not program_id or t[0] == program_id) and (not semester_id or t[1] == semester_id) and (not subject_id or t[2] == subject_id))
            if not triples:
                return np.empty((0, 2)), np.empty((0,)), []
        # Need join for User program/semester
        rec_q = rec_q.join(User, User.id == AttendanceRecord.user_id)
        rec_q = rec_q.filter(or_(*[and_(User.program_id == p, User.semester_id == s, AttendanceRecord.subject_id == subj) for p, s, subj in triples]))
    else:
        if subject_id:
            rec_q = rec_q.filter(AttendanceRecord.subject_id == subject_id)
    # No need to join User for program/semester filter here, we filter students list above
    from collections import defaultdict
    record_map = defaultdict(lambda: {"present": 0, "late": 0})
    for uid, status in rec_q.all():
        # Only count if uid in students scope (for global case, filter later)
        # Quick check: if program/semester filters, ensure uid's program matches
        # For simplicity, count all and later filter via students list
        st = (status or "").lower()
        if st in ("present", "late"):
            record_map[uid][st] += 1

    X_list = []
    y_list = []
    meta = []
    for stu in students:
        # Ensure student's program/semester matches filters (already filtered student_q, but double-check)
        # For teacher_id scope, we already filtered students via program/semester intersection, so okay
        counts = record_map.get(stu.id, {"present": 0, "late": 0})
        present = counts["present"]
        late = counts["late"]
        attendance_rate = (present + late) / total_days if total_days else 0
        late_rate = late / total_days if total_days else 0
        # Features normalized 0-1
        X_list.append([attendance_rate, late_rate])
        percentage = attendance_rate * 100
        label = 1 if percentage < 75 else 0
        y_list.append(label)
        meta.append({"user_id": str(stu.id), "user_name": stu.full_name or stu.username, "attendance_rate": round(attendance_rate, 3), "late_rate": round(late_rate, 3), "percentage": round(percentage, 1), "present": present, "late": late, "total_days": total_days})

    if not X_list:
        return np.empty((0, 2)), np.empty((0,)), []
    X = np.array(X_list, dtype=float)
    y = np.array(y_list, dtype=float)
    return X, y, meta
