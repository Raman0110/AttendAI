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

    def get_pending_for_teacher_filtered(self, db: Session, teacher_id: UUID, triples: list) -> List[LeaveRequest]:
        from sqlalchemy import or_, and_
        if not triples:
            return []
        return db.query(LeaveRequest).options(joinedload(LeaveRequest.subject)).filter(
            LeaveRequest.status == "pending", LeaveRequest.is_deleted == False,
            or_(*[and_(LeaveRequest.program_id == p, LeaveRequest.semester_id == s, LeaveRequest.subject_id == subj) for p, s, subj in triples])
        ).order_by(LeaveRequest.created_at.desc()).all()

    def get_approved_for_student_subject_date(self, db: Session, student_id: UUID, subject_id: UUID, d: any) -> Optional[LeaveRequest]:
        return db.query(LeaveRequest).filter(
            LeaveRequest.student_id == student_id,
            LeaveRequest.subject_id == subject_id,
            LeaveRequest.start_date <= d,
            LeaveRequest.end_date >= d,
            LeaveRequest.status == "approved",
            LeaveRequest.is_deleted == False
        ).first()
