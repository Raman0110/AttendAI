"""Cascade soft-delete helper.

Rule: Deleted = gone (soft-delete kept, never reactivated).
- FK nullable=False (mandatory child) -> child.is_deleted = True
- FK nullable=True (optional parent) -> keep child, NULL the FK (or keep audit log).

All functions assume caller holds a UnitOfWork/transaction; they only
flush, never commit.
"""
from uuid import UUID

from sqlalchemy.orm import Session


def _soft_delete_children(db: Session, model, fk_name: str, parent_id: UUID) -> int:
    rows = (
        db.query(model)
        .filter(getattr(model, fk_name) == parent_id, model.is_deleted == False)
        .all()
    )
    for r in rows:
        r.is_deleted = True
    if rows:
        db.flush()
    return len(rows)


def _nullify_children(db: Session, model, fk_name: str, parent_id: UUID) -> int:
    rows = (
        db.query(model)
        .filter(getattr(model, fk_name) == parent_id, model.is_deleted == False)
        .all()
    )
    for r in rows:
        setattr(r, fk_name, None)
    if rows:
        db.flush()
    return len(rows)


def cascade_on_user_delete(db: Session, user_id: UUID) -> None:
    from app.modules.auth.UserRole import UserRole
    from app.modules.teacher_assignment.TeacherAssignment import TeacherAssignment
    from app.modules.class_session.ClassSession import ClassSession
    from app.modules.class_schedule.ClassScheduleSlot import ClassScheduleSlot
    from app.modules.attendance.AttendanceRecord import AttendanceRecord
    from app.modules.face_encoding.FaceEncoding import FaceEncoding
    from app.modules.leave.LeaveRequest import LeaveRequest
    from app.modules.notification.Notification import Notification

    _soft_delete_children(db, UserRole, "user_id", user_id)
    _soft_delete_children(db, TeacherAssignment, "teacher_id", user_id)
    _soft_delete_children(db, ClassSession, "teacher_id", user_id)
    _soft_delete_children(db, ClassScheduleSlot, "teacher_id", user_id)
    _soft_delete_children(db, AttendanceRecord, "user_id", user_id)
    _soft_delete_children(db, FaceEncoding, "user_id", user_id)
    _soft_delete_children(db, LeaveRequest, "student_id", user_id)
    _soft_delete_children(db, Notification, "user_id", user_id)
    # Optional reviewer link: keep leave, clear reviewer
    _nullify_children(db, LeaveRequest, "reviewed_by", user_id)


def cascade_on_program_delete(db: Session, program_id: UUID) -> None:
    from app.modules.auth.User import User
    from app.modules.holiday.Holiday import Holiday
    from app.modules.program_semester.ProgramSemester import ProgramSemester
    from app.modules.program_semester_subject.ProgramSemesterSubject import ProgramSemesterSubject
    from app.modules.teacher_assignment.TeacherAssignment import TeacherAssignment
    from app.modules.class_session.ClassSession import ClassSession
    from app.modules.class_schedule.ClassScheduleSlot import ClassScheduleSlot
    from app.modules.leave.LeaveRequest import LeaveRequest

    _soft_delete_children(db, ProgramSemester, "program_id", program_id)
    _soft_delete_children(db, ProgramSemesterSubject, "program_id", program_id)
    _soft_delete_children(db, ClassScheduleSlot, "program_id", program_id)
    _soft_delete_children(db, TeacherAssignment, "program_id", program_id)
    _soft_delete_children(db, ClassSession, "program_id", program_id)
    _soft_delete_children(db, LeaveRequest, "program_id", program_id)
    # Optional links: keep child, NULL the FK
    _nullify_children(db, User, "program_id", program_id)
    _nullify_children(db, Holiday, "program_id", program_id)


def cascade_on_semester_delete(db: Session, semester_id: UUID) -> None:
    from app.modules.auth.User import User
    from app.modules.program_semester.ProgramSemester import ProgramSemester
    from app.modules.program_semester_subject.ProgramSemesterSubject import ProgramSemesterSubject
    from app.modules.teacher_assignment.TeacherAssignment import TeacherAssignment
    from app.modules.class_session.ClassSession import ClassSession
    from app.modules.class_schedule.ClassScheduleSlot import ClassScheduleSlot
    from app.modules.leave.LeaveRequest import LeaveRequest

    _soft_delete_children(db, ProgramSemester, "semester_id", semester_id)
    _soft_delete_children(db, ProgramSemesterSubject, "semester_id", semester_id)
    _soft_delete_children(db, ClassScheduleSlot, "semester_id", semester_id)
    _soft_delete_children(db, TeacherAssignment, "semester_id", semester_id)
    _soft_delete_children(db, ClassSession, "semester_id", semester_id)
    _soft_delete_children(db, LeaveRequest, "semester_id", semester_id)
    _nullify_children(db, User, "semester_id", semester_id)


def cascade_on_subject_delete(db: Session, subject_id: UUID) -> None:
    from app.modules.program_semester_subject.ProgramSemesterSubject import ProgramSemesterSubject
    from app.modules.teacher_assignment.TeacherAssignment import TeacherAssignment
    from app.modules.class_session.ClassSession import ClassSession
    from app.modules.class_schedule.ClassScheduleSlot import ClassScheduleSlot
    from app.modules.attendance.AttendanceRecord import AttendanceRecord
    from app.modules.leave.LeaveRequest import LeaveRequest

    _soft_delete_children(db, ProgramSemesterSubject, "subject_id", subject_id)
    _soft_delete_children(db, ClassScheduleSlot, "subject_id", subject_id)
    _soft_delete_children(db, TeacherAssignment, "subject_id", subject_id)
    _soft_delete_children(db, ClassSession, "subject_id", subject_id)
    _soft_delete_children(db, AttendanceRecord, "subject_id", subject_id)
    _soft_delete_children(db, LeaveRequest, "subject_id", subject_id)


def cascade_on_role_delete(db: Session, role_id: UUID) -> None:
    from app.modules.auth.UserRole import UserRole
    from app.modules.authorization.RoleModulePermission import RoleModulePermission

    _soft_delete_children(db, UserRole, "role_id", role_id)
    _soft_delete_children(db, RoleModulePermission, "role_id", role_id)


def cascade_on_module_delete(db: Session, module_id: UUID) -> None:
    from app.modules.authorization.ModulePermission import ModulePermission

    for mp in (
        db.query(ModulePermission)
        .filter(ModulePermission.module_id == module_id, ModulePermission.is_deleted == False)
        .all()
    ):
        mp.is_deleted = True
        db.flush()
        cascade_on_module_permission_delete(db, mp.id)


def cascade_on_permission_delete(db: Session, permission_id: UUID) -> None:
    from app.modules.authorization.ModulePermission import ModulePermission

    for mp in (
        db.query(ModulePermission)
        .filter(ModulePermission.permission_id == permission_id, ModulePermission.is_deleted == False)
        .all()
    ):
        mp.is_deleted = True
        db.flush()
        cascade_on_module_permission_delete(db, mp.id)


def cascade_on_module_permission_delete(db: Session, module_permission_id: UUID) -> None:
    from app.modules.authorization.RoleModulePermission import RoleModulePermission

    _soft_delete_children(db, RoleModulePermission, "module_permission_id", module_permission_id)
