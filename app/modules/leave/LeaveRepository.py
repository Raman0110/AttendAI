from typing import List, Optional
from uuid import UUID
from sqlalchemy.orm import Session, joinedload
from app.core.base_repository import BaseRepository
from app.modules.leave.LeaveRequest import LeaveRequest

class LeaveRepository(BaseRepository[LeaveRequest]):
    def __init__(self):
        super().__init__(LeaveRequest)

    def get_by_student(self, db: Session, student_id: UUID) -> List[LeaveRequest]:
        return db.query(LeaveRequest).options(joinedload(LeaveRequest.subject)).filter(LeaveRequest.student_id == student_id, LeaveRequest.is_deleted == False).order_by(LeaveRequest.created_at.desc()).all()

    def get_pending_for_teacher(self, db: Session, teacher_id: UUID) -> List[LeaveRequest]:
        # Teacher sees leaves for subjects they teach - handled in service via triple OR, here just pending
        return db.query(LeaveRequest).options(joinedload(LeaveRequest.subject)).filter(LeaveRequest.status == "pending", LeaveRequest.is_deleted == False).order_by(LeaveRequest.created_at.desc()).all()

    def get_pending_for_teacher_filtered(self, db: Session, teacher_id: UUID, pairs: list) -> List[LeaveRequest]:
        from sqlalchemy import or_, and_
        if not pairs:
            return []
        return db.query(LeaveRequest).options(joinedload(LeaveRequest.subject)).filter(
            LeaveRequest.status == "pending", LeaveRequest.is_deleted == False,
            or_(*[and_(LeaveRequest.program_id == p, LeaveRequest.semester_id == s) for p, s in pairs])
        ).order_by(LeaveRequest.created_at.desc()).all()

    def get_approved_for_student_date(self, db: Session, student_id: UUID, d: any) -> Optional[LeaveRequest]:
        return db.query(LeaveRequest).filter(
            LeaveRequest.student_id == student_id,
            LeaveRequest.start_date <= d,
            LeaveRequest.end_date >= d,
            LeaveRequest.status == "approved",
            LeaveRequest.is_deleted == False
        ).first()

    def get_approved_for_student_subject_date(self, db: Session, student_id: UUID, subject_id: UUID, d: any) -> Optional[LeaveRequest]:
        # Legacy per-subject lookup (old rows); day-based check ignores subject.
        return self.get_approved_for_student_date(db, student_id, d)

    def get_history_for_teacher(self, db: Session, teacher_id: UUID, status: Optional[str] = None, skip: int = 0, limit: int = 100) -> List[LeaveRequest]:
        from sqlalchemy import or_, and_
        from app.modules.teacher_assignment.TeacherAssignment import TeacherAssignment
        assignments = db.query(TeacherAssignment).filter(TeacherAssignment.teacher_id == teacher_id, TeacherAssignment.is_deleted == False).all()
        if not assignments:
            return []
        pairs = set((a.program_id, a.semester_id) for a in assignments)
        q = db.query(LeaveRequest).options(joinedload(LeaveRequest.subject)).filter(LeaveRequest.is_deleted == False)
        if status:
            q = q.filter(LeaveRequest.status == status)
        q = q.filter(or_(*[and_(LeaveRequest.program_id == p, LeaveRequest.semester_id == s) for p, s in pairs]))
        return q.order_by(LeaveRequest.updated_at.desc()).offset(skip).limit(limit).all()
