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
        if payload.start_date < date.today():
            raise BadRequestException("Leave cannot start in the past")
        if not student.program_id or not student.semester_id:
            raise BadRequestException("Student is not enrolled in a program and semester")
        # Block overlapping pending leave for the same student (day-based)
        overlap = (
            db.query(LeaveRequest)
            .filter(
                LeaveRequest.student_id == student.id,
                LeaveRequest.status == "pending",
                LeaveRequest.start_date <= payload.end_date,
                LeaveRequest.end_date >= payload.start_date,
                LeaveRequest.is_deleted == False,
            )
            .first()
        )
        if overlap:
            raise BadRequestException("You already have a pending leave covering these dates")
        leave = LeaveRequest(
            student_id=student.id,
            program_id=student.program_id,
            semester_id=student.semester_id,
            subject_id=None,
            start_date=payload.start_date,
            end_date=payload.end_date,
            leave_type=payload.leave_type,
            reason=payload.reason,
            status="pending"
        )
        with UnitOfWork(db) as uow:
            self._repo.add(db, leave)
            uow.commit()
        result = self._to_response(db, leave)
        # Notify teachers assigned to this program+semester (any subject, in-app + email)
        try:
            from app.modules.notification.NotificationService import NotificationService
            from app.modules.email_template.EmailTemplateService import EmailTemplateService
            from app.modules.email_template.EmailTasks import send_email_background
            teacher_ids = {
                t.teacher_id for t in db.query(TeacherAssignment).filter(
                    TeacherAssignment.program_id == student.program_id,
                    TeacherAssignment.semester_id == student.semester_id,
                    TeacherAssignment.is_deleted == False
                ).all()
            }
            for teacher_id in teacher_ids:
                try:
                    NotificationService().create_for_user(
                        db, teacher_id,
                        f"Leave Request — {student.full_name or student.username} ({payload.leave_type})",
                        f"{student.full_name or student.username} requested {payload.leave_type} leave {payload.start_date} to {payload.end_date}. Reason: {payload.reason or '-'}",
                        "leave_request",
                        "/leave-requests"
                    )
                except Exception:
                    pass
                try:
                    teacher = db.query(User).filter(User.id == teacher_id, User.is_deleted == False).first()
                    teacher_email = getattr(teacher, "email", None) if teacher else None
                    if teacher_email:
                        context = {
                            "student_name": student.full_name or student.username,
                            "username": student.username,
                            "leave_type": payload.leave_type,
                            "start_date": str(payload.start_date),
                            "end_date": str(payload.end_date),
                            "reason": payload.reason or "-",
                            "institution": "AttendAI",
                        }
                        fallback_subject = "Leave Request — {student_name} ({leave_type})"
                        fallback_body = (
                            "Dear Teacher,\n\n"
                            "{student_name} ({username}) has requested {leave_type} leave "
                            "from {start_date} to {end_date}.\n\n"
                            "Reason: {reason}\n\n"
                            "Please review it in AttendAI under Leave Requests.\n\n"
                            "Regards,\n{institution}"
                        )
                        subject, body = EmailTemplateService().render_typed(
                            db, "leave_request", context, fallback_subject, fallback_body
                        )
                        send_email_background(str(teacher_email), subject, body, kind="leave_request")
                except Exception:
                    pass
        except Exception as ex:
            import logging
            logging.getLogger(__name__).warning(f"[leave notify teacher] failed: {ex}")
        return [result]

    def get_my(self, db: Session, student_id: UUID) -> List[LeaveResponseDto]:
        leaves = self._repo.get_by_student(db, student_id)
        return [self._to_response(db, l) for l in leaves]

    def get_pending_for_teacher(self, db: Session, teacher_id: UUID) -> List[LeaveResponseDto]:
        # Teacher sees day-leaves of students in programs/semesters they teach (any subject)
        assignments = db.query(TeacherAssignment).filter(TeacherAssignment.teacher_id == teacher_id, TeacherAssignment.is_deleted == False).all()
        if not assignments:
            return []
        pairs = set((a.program_id, a.semester_id) for a in assignments)
        leaves = self._repo.get_pending_for_teacher_filtered(db, teacher_id, list(pairs))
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
        # Verify teacher teaches this student's program+semester (any subject, day-based leave)
        assignment = db.query(TeacherAssignment).filter(
            TeacherAssignment.teacher_id == teacher_id,
            TeacherAssignment.program_id == leave.program_id,
            TeacherAssignment.semester_id == leave.semester_id,
            TeacherAssignment.is_deleted == False
        ).first()
        if not assignment:
            raise BadRequestException("You are not assigned to this student's program and semester")
        leave.status = payload.status
        leave.reviewed_by = teacher_id
        leave.reviewed_at = date.today()
        leave.review_remarks = payload.remarks.strip() if payload.remarks else None
        with UnitOfWork(db) as uow:
            self._repo.update(db, leave)
            uow.commit()
        # If approved, mark student's attendance in range as excused (all subjects, whole days)
        if leave.status == "approved":
            from app.modules.attendance.AttendanceRecord import AttendanceRecord
            records = db.query(AttendanceRecord).filter(
                AttendanceRecord.user_id == leave.student_id,
                AttendanceRecord.date >= leave.start_date,
                AttendanceRecord.date <= leave.end_date,
                AttendanceRecord.is_deleted == False
            ).all()
            for r in records:
                r.is_excused = True
            db.commit()
        # Notify student of review result (in-app + email)
        try:
            from app.modules.notification.NotificationService import NotificationService
            from app.modules.email_template.EmailTemplateService import EmailTemplateService
            from app.modules.email_template.EmailTasks import send_email_background
            from app.modules.auth.User import User as _U
            reviewer = db.query(_U).filter(_U.id == teacher_id).first()
            reviewer_name = reviewer.full_name if reviewer and reviewer.full_name else str(teacher_id)[:8]
            stu = db.query(User).filter(User.id == leave.student_id).first()
            notif_title = f"Leave {payload.status.title()} — {leave.start_date} to {leave.end_date}"
            notif_body = f"Your {leave.leave_type} leave {leave.start_date} to {leave.end_date} was {payload.status} by {reviewer_name}."
            if payload.remarks:
                notif_body += f" Remarks: {payload.remarks}"
            NotificationService().create_for_user(db, leave.student_id, notif_title, notif_body, f"leave_{payload.status}", "/my-leaves")
            try:
                student_email = getattr(stu, "email", None) if stu else None
                if student_email:
                    context = {
                        "student_name": (stu.full_name or stu.username) if stu else "",
                        "leave_type": leave.leave_type,
                        "start_date": str(leave.start_date),
                        "end_date": str(leave.end_date),
                        "status": payload.status,
                        "reviewer_name": reviewer_name,
                        "remarks": payload.remarks or "-",
                        "institution": "AttendAI",
                    }
                    fallback_subject = "Leave {status} — {start_date} to {end_date}"
                    fallback_body = (
                        "Dear {student_name},\n\n"
                        "Your {leave_type} leave from {start_date} to {end_date} "
                        "was {status} by {reviewer_name}.\n\n"
                        "Remarks: {remarks}\n\n"
                        "Regards,\n{institution}"
                    )
                    subject, body = EmailTemplateService().render_typed(
                        db, "leave_review", context, fallback_subject, fallback_body
                    )
                    send_email_background(str(student_email), subject, body, kind="leave_review")
            except Exception:
                pass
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

    def is_excused(self, db: Session, student_id: UUID, d: date, subject_id: UUID | None = None) -> bool:
        return self._repo.get_approved_for_student_date(db, student_id, d) is not None
