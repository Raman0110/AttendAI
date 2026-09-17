from datetime import date
from typing import List, Optional
from uuid import UUID
from sqlalchemy.orm import Session
from sqlalchemy import or_, and_
from app.core.exceptions import NotFoundException, BadRequestException
from app.core.unit_of_work import UnitOfWork
from app.modules.leave.LeaveRequest import LeaveRequest
from app.modules.leave.LeaveRepository import LeaveRepository
from app.modules.leave.Dtos.LeaveRequestDto import LeaveCreateRequestDto, LeaveReviewRequestDto, LeaveResponseDto
from app.modules.auth.User import User
from app.modules.teacher_assignment.TeacherAssignment import TeacherAssignment

class LeaveService:
    def __init__(self):
        self._repo = LeaveRepository()

    def create(self, db: Session, student: User, payload: LeaveCreateRequestDto) -> List[LeaveResponseDto]:
        if payload.start_date > payload.end_date:
            raise BadRequestException("start_date must be <= end_date")
        if not payload.subject_ids:
            raise BadRequestException("At least one subject required")
        results = []
        for subj_id in payload.subject_ids:
            # Check duplicate pending for same subject and overlapping dates?
            leave = LeaveRequest(
                student_id=student.id,
                program_id=student.program_id,
                semester_id=student.semester_id,
                subject_id=subj_id,
                start_date=payload.start_date,
                end_date=payload.end_date,
                leave_type=payload.leave_type,
                reason=payload.reason,
                status="pending"
            )
            with UnitOfWork(db) as uow:
                self._repo.add(db, leave)
                uow.commit()
            results.append(self._to_response(db, leave))
        # Notify teachers assigned to this program/semester/subject (in-app + WS)
        try:
            from app.modules.notification.NotificationService import NotificationService
            from app.modules.subject.SubjectRepository import SubjectRepository
            subject_names = {}
            for r in results:
                subj = SubjectRepository().get_by_id(db, r.subject_id)
                subject_names[r.subject_id] = subj.name if subj else str(r.subject_id)[:8]
            # Find teachers for each subject's triple
            for subj_id in payload.subject_ids:
                teachers = db.query(TeacherAssignment).filter(
                    TeacherAssignment.program_id == student.program_id,
                    TeacherAssignment.semester_id == student.semester_id,
                    TeacherAssignment.subject_id == subj_id,
                    TeacherAssignment.is_deleted == False
                ).all()
                for t in teachers:
                    try:
                        NotificationService().create_for_user(
                            db, t.teacher_id,
                            f"Leave Request — {student.full_name or student.username} ({payload.leave_type})",
                            f"{student.full_name or student.username} requested {payload.leave_type} leave for {subject_names.get(subj_id, 'subject')} {payload.start_date} to {payload.end_date}. Reason: {payload.reason or '-'}",
                            "leave_request",
                            "/leave-requests"
                        )
                    except Exception:
                        pass
        except Exception as ex:
            import logging
            logging.getLogger(__name__).warning(f"[leave notify teacher] failed: {ex}")
        return results

    def get_my(self, db: Session, student_id: UUID) -> List[LeaveResponseDto]:
        leaves = self._repo.get_by_student(db, student_id)
        return [self._to_response(db, l) for l in leaves]

    def get_pending_for_teacher(self, db: Session, teacher_id: UUID) -> List[LeaveResponseDto]:
        # Get teacher assignments
        assignments = db.query(TeacherAssignment).filter(TeacherAssignment.teacher_id == teacher_id, TeacherAssignment.is_deleted == False).all()
        if not assignments:
            return []
        triples = set((a.program_id, a.semester_id, a.subject_id) for a in assignments)
        leaves = self._repo.get_pending_for_teacher_filtered(db, teacher_id, list(triples))
        return [self._to_response(db, l) for l in leaves]

    def get_history_for_teacher(self, db: Session, teacher_id: UUID, status: Optional[str] = None, skip: int = 0, limit: int = 100) -> List[LeaveResponseDto]:
        leaves = self._repo.get_history_for_teacher(db, teacher_id, status, skip, limit)
        return [self._to_response(db, l) for l in leaves]

    def review(self, db: Session, leave_id: UUID, teacher_id: UUID, payload: LeaveReviewRequestDto) -> LeaveResponseDto:
        leave = self._repo.get_by_id(db, leave_id)
        if not leave or leave.is_deleted:
            raise NotFoundException("Leave request not found")
        if leave.status != "pending":
            raise BadRequestException("Already reviewed")
        if payload.status == "rejected" and not (payload.remarks and payload.remarks.strip()):
            raise BadRequestException("Rejection requires remarks")
        # Verify teacher teaches this subject
        assignment = db.query(TeacherAssignment).filter(
            TeacherAssignment.teacher_id == teacher_id,
            TeacherAssignment.program_id == leave.program_id,
            TeacherAssignment.semester_id == leave.semester_id,
            TeacherAssignment.subject_id == leave.subject_id,
            TeacherAssignment.is_deleted == False
        ).first()
        if not assignment:
            raise BadRequestException("You are not assigned to this subject")
        leave.status = payload.status
        leave.reviewed_by = teacher_id
        leave.reviewed_at = date.today()
        leave.review_remarks = payload.remarks.strip() if payload.remarks else None
        with UnitOfWork(db) as uow:
            self._repo.update(db, leave)
            uow.commit()
        # If approved, mark existing attendance in range as excused (if any)
        if leave.status == "approved":
            from app.modules.attendance.AttendanceRecord import AttendanceRecord
            records = db.query(AttendanceRecord).filter(
                AttendanceRecord.user_id == leave.student_id,
                AttendanceRecord.subject_id == leave.subject_id,
                AttendanceRecord.date >= leave.start_date,
                AttendanceRecord.date <= leave.end_date,
                AttendanceRecord.is_deleted == False
            ).all()
            for r in records:
                r.is_excused = True
            db.commit()
        # Notify student of review result
        try:
            from app.modules.notification.NotificationService import NotificationService
            from app.modules.auth.User import User as _U
            reviewer = db.query(_U).filter(_U.id == teacher_id).first()
            reviewer_name = reviewer.full_name if reviewer and reviewer.full_name else str(teacher_id)[:8]
            stu = db.query(User).filter(User.id == leave.student_id).first()
            subj_name = leave.subject.name if leave.subject else str(leave.subject_id)[:8]
            notif_title = f"Leave {payload.status.title()} — {subj_name}"
            notif_body = f"Your {leave.leave_type} leave {leave.start_date} to {leave.end_date} for {subj_name} was {payload.status} by {reviewer_name}."
            if payload.remarks:
                notif_body += f" Remarks: {payload.remarks}"
            NotificationService().create_for_user(db, leave.student_id, notif_title, notif_body, f"leave_{payload.status}", "/my-leaves")
        except Exception as ex:
            import logging
            logging.getLogger(__name__).warning(f"[leave notify student] failed: {ex}")
        return self._to_response(db, leave)

    def _to_response(self, db: Session, leave: LeaveRequest) -> LeaveResponseDto:
        # Resolve names
        student = db.query(User).filter(User.id == leave.student_id).first()
        return LeaveResponseDto(
            id=leave.id,
            student_id=leave.student_id,
            student_name=student.full_name if student else str(leave.student_id)[:8],
            program_id=leave.program_id,
            semester_id=leave.semester_id,
            subject_id=leave.subject_id,
            subject_name=leave.subject.name if leave.subject else None,
            start_date=leave.start_date,
            end_date=leave.end_date,
            leave_type=leave.leave_type,
            reason=leave.reason,
            status=leave.status,
            reviewed_by=leave.reviewed_by,
            review_remarks=leave.review_remarks,
            created_at=leave.created_at
        )

    def is_excused(self, db: Session, student_id: UUID, subject_id: UUID, d: date) -> bool:
        return self._repo.get_approved_for_student_subject_date(db, student_id, subject_id, d) is not None
