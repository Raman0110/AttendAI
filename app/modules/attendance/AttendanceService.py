import logging
from typing import List, Optional, Tuple, cast
from uuid import UUID
from datetime import date, datetime, time

import numpy as np
from sqlalchemy.orm import Session

from app.core.exceptions import NotFoundException, BadRequestException, ConflictException
from app.core.face_analyzer import FaceAnalyzer
from app.core.unit_of_work import UnitOfWork
from app.modules.attendance.Contracts.IAttendanceService import IAttendanceService
from app.modules.attendance.Contracts.IAttendanceRepository import IAttendanceRepository
from app.modules.attendance.Dtos.AttendanceRequestDto import AttendanceCreateRequestDto, AttendanceUpdateRequestDto
from app.modules.attendance.Dtos.AttendanceResponseDto import AttendanceResponseDto
from app.modules.attendance.Dtos.FaceScanBatchResponseDto import FaceScanBatchResponseDto, ScanMatchResult
from app.modules.attendance.Mappers.AttendanceMapper import AttendanceMapper
from app.modules.attendance.AttendanceRecord import AttendanceRecord
from app.modules.attendance.AttendanceRepository import AttendanceRepository
from app.modules.face_encoding.FaceEncodingRepository import FaceEncodingRepository
from app.modules.class_session.ClassSessionRepository import ClassSessionRepository
from app.modules.teacher_assignment.TeacherAssignmentRepository import TeacherAssignmentRepository
from app.modules.subject.SubjectRepository import SubjectRepository
from app.modules.auth.AuthRepository import AuthRepository
from app.modules.attendance.Dtos.AttendanceSummaryDto import AttendanceSummaryDto, AttendanceSummaryResponseDto
from app.modules.attendance.AlreadyMarkedCache import should_suppress, mark_notified
from app.modules.holiday.HolidayRepository import HolidayRepository

logger = logging.getLogger(__name__)

MATCH_THRESHOLD = 0.35
MARGIN = 0.1
LATE_THRESHOLD_MINUTES = 10

BatchRecord = Tuple[AttendanceRecord, Optional[str], float]
ImageBatchRecord = Tuple[AttendanceRecord, Optional[str], float, Optional[List[float]], Optional[List[List[float]]]]


def _l2_normalize(v: np.ndarray) -> np.ndarray:
    norm = np.linalg.norm(v)
    if norm == 0:
        return v
    return v / norm


def _find_best_match(
    embedding: List[float],
    stored_encodings: list,
    threshold: float = MATCH_THRESHOLD,
    margin: float = MARGIN,
) -> Tuple[Optional[UUID], float, Optional[str]]:
    emb = np.array(embedding, dtype=np.float32)
    emb = _l2_normalize(emb)

    user_vectors: dict[UUID, list[np.ndarray]] = {}
    user_names: dict[UUID, str] = {}

    target_dim = len(embedding)

    for fe in stored_encodings:
        vec = None
        if fe.embedding_512 and len(fe.embedding_512) == target_dim:
            vec = np.array(fe.embedding_512, dtype=np.float32)
        elif fe.encoding and len(fe.encoding) == target_dim:
            vec = np.array(fe.encoding, dtype=np.float32)
        if vec is None:
            continue
        vec = _l2_normalize(vec)
        uid = cast(UUID, fe.user_id)
        user_vectors.setdefault(uid, []).append(vec)
        user = fe.user
        user_full_name = cast(Optional[str], user.full_name) if user is not None else None
        if user_full_name and uid not in user_names:
            user_names[uid] = user_full_name

    if not user_vectors:
        return None, 1.0, None

    distances: list[tuple[UUID, float, Optional[str]]] = []
    for uid, vecs in user_vectors.items():
        centroid = np.mean(vecs, axis=0)
        centroid = _l2_normalize(centroid)
        cos_sim = float(np.dot(centroid, emb))
        cos_dist = 1.0 - cos_sim
        distances.append((uid, cos_dist, user_names.get(uid)))

    distances.sort(key=lambda x: x[1])

    best_id, best_dist, best_name = distances[0]

    if best_dist >= threshold:
        return None, best_dist, None

    if len(distances) >= 2:
        second_dist = distances[1][1]
        if second_dist - best_dist < margin:
            return None, best_dist, None

    return best_id, best_dist, best_name


class AttendanceService(IAttendanceService):

    def __init__(self):
        self._repo: IAttendanceRepository = AttendanceRepository()
        self._face_repo = FaceEncodingRepository()
        self._session_repo = ClassSessionRepository()
        self._assignment_repo = TeacherAssignmentRepository()
        self._subject_repo = SubjectRepository()
        self._auth_repo = AuthRepository()
        self._holiday_repo = HolidayRepository()

    def _assert_not_holiday(self, db: Session, program_id: Optional[UUID], check_date: date) -> None:
        try:
            dates = self._holiday_repo.get_distinct_dates_in_range(db, program_id, check_date, check_date)
            if check_date in dates:
                raise BadRequestException(f"Cannot proceed: {check_date} is a holiday for this program. Attendance is disabled.")
        except BadRequestException:
            raise
        except Exception as ex:
            logger.warning(f"[_assert_not_holiday] skipped: {ex}")

    def _validate_scan_context(self, db: Session, teacher_id: UUID, program_id: UUID, semester_id: UUID, subject_id: UUID) -> None:
        # Block if today is holiday for this program
        self._assert_not_holiday(db, program_id, date.today())
        assignment = self._assignment_repo.get_by_teacher_program_semester_subject(db, teacher_id, program_id, semester_id, subject_id)
        if assignment is None:
            raise BadRequestException("You are not assigned to teach this subject for the selected program and semester")

        subject = self._subject_repo.get_by_id(db, subject_id)
        if subject is None:
            raise NotFoundException(f"Subject with id {subject_id} not found")
        subject_duration = cast(Optional[int], subject.duration)
        if subject_duration is None or subject_duration <= 0:
            raise BadRequestException("Subject duration not set by admin. Scanning is disabled until duration is configured.")

    def _validate_student_enrollment(self, db: Session, user_id: UUID, program_id: UUID, semester_id: UUID) -> bool:
        user = self._auth_repo.get_by_id(db, user_id)
        if user is None:
            return False
        if user.role != "student":
            return False
        user_program_id = cast(Optional[UUID], user.program_id)
        user_semester_id = cast(Optional[UUID], user.semester_id)
        return user_program_id == program_id and user_semester_id == semester_id

    def get_by_user(self, db: Session, user_id: UUID) -> List[AttendanceResponseDto]:
        records = self._repo.get_by_user(db, user_id)
        return [AttendanceMapper.to_response(r) for r in records]

    def get_by_user_with_filters(self, db: Session, user_id: UUID, start_date: Optional[date] = None, end_date: Optional[date] = None, subject_id: Optional[UUID] = None, status: Optional[str] = None, skip: int = 0, limit: int = 100) -> List[AttendanceResponseDto]:
        records = self._repo.get_by_user_with_filters(db, user_id, start_date, end_date, subject_id, status, skip, limit)
        return [AttendanceMapper.to_response(r) for r in records]

    def get_by_id(self, db: Session, record_id: UUID) -> AttendanceResponseDto:
        record = self._repo.get_by_id(db, record_id)
        if record is None:
            raise NotFoundException(f"Attendance record with id {record_id} not found")
        return AttendanceMapper.to_response(record)

    def get_by_date(self, db: Session, date: date) -> List[AttendanceResponseDto]:
        records = self._repo.get_by_date(db, date)
        return [AttendanceMapper.to_response(r) for r in records]

    def get_by_date_range(self, db: Session, start_date: date, end_date: date) -> List[AttendanceResponseDto]:
        records = self._repo.get_by_date_range(db, start_date, end_date)
        return [AttendanceMapper.to_response(r) for r in records]

    def get_by_date_with_filters(
        self, db: Session, date: date,
        program_id: Optional[UUID] = None,
        semester_id: Optional[UUID] = None,
        subject_id: Optional[UUID] = None,
    ) -> List[AttendanceResponseDto]:
        records = self._repo.get_by_date_with_filters(db, date, program_id, semester_id, subject_id)
        return [AttendanceMapper.to_response(r) for r in records]

    def scan_one(self, db: Session, encoding: List[float], subject_id: UUID) -> AttendanceResponseDto:
        all_encodings = self._face_repo.get_all_active(db)
        if not all_encodings:
            raise NotFoundException("No face encodings registered in the system")

        matched_user_id, distance, _ = _find_best_match(encoding, all_encodings, MATCH_THRESHOLD)
        if matched_user_id is None:
            raise NotFoundException("Face not recognized")

        existing = self._repo.get_by_user_and_date_and_subject(db, matched_user_id, datetime.now().date(), subject_id)
        if existing is not None:
            return AttendanceMapper.to_response(existing)

        return self._create_attendance(db, matched_user_id, subject_id, distance)

    def scan_batch(self, db: Session, encodings: List[List[float]], program_id: UUID, semester_id: UUID, subject_id: UUID, suppress_already_marked: bool = False) -> FaceScanBatchResponseDto:
        all_encodings = self._face_repo.get_all_active(db)
        results: List[ScanMatchResult] = []

        if not all_encodings:
            for _ in encodings:
                results.append(ScanMatchResult(status="unrecognized"))
            return FaceScanBatchResponseDto(results=results)

        today = datetime.now().date()
        new_records: List[BatchRecord] = []

        for enc in encodings:
            user_id, distance, user_name = _find_best_match(enc, all_encodings, MATCH_THRESHOLD)
            if user_id is None:
                results.append(ScanMatchResult(status="unrecognized"))
                continue

            if not self._validate_student_enrollment(db, user_id, program_id, semester_id):
                results.append(ScanMatchResult(
                    user_id=user_id,
                    user_name=user_name,
                    confidence=round(1.0 - distance, 4),
                    status="not_enrolled",
                ))
                continue

            confidence = round(1.0 - distance, 4)
            existing = self._repo.get_by_user_and_date_and_subject(db, user_id, today, subject_id)
            scan_status = self._get_scan_status(db, program_id, semester_id, subject_id)

            if existing is not None:
                # Show once per session: suppress duplicate already_marked popups
                if suppress_already_marked:
                    # Never show: skip entirely
                    continue
                if should_suppress(program_id, semester_id, subject_id, today, user_id):
                    logger.info(f"[scan_batch] suppressing duplicate already_marked for user={user_id} session={program_id}/{semester_id}/{subject_id}/{today}")
                    continue
                mark_notified(program_id, semester_id, subject_id, today, user_id)
                results.append(
                    ScanMatchResult(
                        user_id=user_id,
                        user_name=user_name,
                        confidence=confidence,
                        status="already_marked",
                        attendance=AttendanceMapper.to_response(existing),
                    )
                )
            else:
                dto = AttendanceCreateRequestDto(
                    user_id=user_id,
                    subject_id=subject_id,
                    date=today,
                    time=datetime.now().time(),
                    status=scan_status,
                    confidence=confidence,
                )
                record = AttendanceMapper.to_entity(dto)
                new_records.append((record, user_name, confidence))
                results.append(ScanMatchResult(status="pending"))

        if new_records:
            with UnitOfWork(db) as uow:
                for record, _, _ in new_records:
                    self._repo.add(db, record)
                uow.commit()
            idx = 0
            for i, r in enumerate(results):
                if r.status == "pending":
                    record, user_name, confidence = new_records[idx]
                    att = AttendanceMapper.to_response(record)
                    results[i] = ScanMatchResult(
                        user_id=cast(UUID, record.user_id),
                        user_name=user_name,
                        confidence=confidence,
                        status="matched",
                        attendance=att,
                    )
                    idx += 1
            self._notify_late_scan_db(db, new_records, program_id, semester_id)

        return FaceScanBatchResponseDto(results=results)

    def _get_scan_status(self, db: Session, program_id: UUID, semester_id: UUID, subject_id: UUID) -> str:
        today = datetime.now().date()
        session = self._session_repo.get_active(db, program_id, semester_id, subject_id, today)
        if session is not None:
            started_at = cast(Optional[datetime], session.started_at)
            if started_at is not None:
                elapsed = (datetime.now() - started_at).total_seconds() / 60
                logger.info(f"[_get_scan_status] session found: id={session.id}, started_at={started_at}, elapsed={elapsed:.2f}min")
                if elapsed > LATE_THRESHOLD_MINUTES:
                    return "late"
        else:
            started_at = None

        if started_at is None:
            logger.info(f"[_get_scan_status] no active session found: program={program_id}, semester={semester_id}, subject={subject_id}, session={session}")
        return "present"

    def scan_batch_from_images(
        self, db: Session, images: List[str], program_id: UUID, semester_id: UUID, subject_id: UUID,
        teacher_id: UUID,
        suppress_already_marked: bool = False,
    ) -> FaceScanBatchResponseDto:
        self._validate_scan_context(db, teacher_id, program_id, semester_id, subject_id)

        analyzer = FaceAnalyzer.get_instance()
        all_encodings = self._face_repo.get_all_active(db)
        results: List[ScanMatchResult] = []

        if not all_encodings:
            for _ in images:
                results.append(ScanMatchResult(status="unrecognized"))
            return FaceScanBatchResponseDto(results=results)

        embeddings = analyzer.extract_batch(images)
        today = datetime.now().date()
        new_records: List[ImageBatchRecord] = []

        for emb_result in embeddings:
            if emb_result is None:
                results.append(ScanMatchResult(status="unrecognized"))
                continue

            box = cast(Optional[List[float]], emb_result.get("box"))
            landmarks = cast(Optional[List[List[float]]], emb_result.get("landmarks"))
            if not emb_result.get("is_real", True):
                results.append(ScanMatchResult(status="spoof", box=box, landmarks=landmarks))
                continue

            embedding = cast(List[float], emb_result["embedding"])
            user_id, distance, user_name = _find_best_match(embedding, all_encodings, MATCH_THRESHOLD)
            if user_id is None:
                results.append(ScanMatchResult(status="unrecognized", box=box, landmarks=landmarks))
                continue

            if not self._validate_student_enrollment(db, user_id, program_id, semester_id):
                results.append(ScanMatchResult(
                    user_id=user_id,
                    user_name=user_name,
                    confidence=round(1.0 - distance, 4),
                    status="not_enrolled",
                    box=box,
                    landmarks=landmarks,
                ))
                continue

            confidence = round(1.0 - distance, 4)
            existing = self._repo.get_by_user_and_date_and_subject(db, user_id, today, subject_id)
            scan_status = self._get_scan_status(db, program_id, semester_id, subject_id)

            if existing is not None:
                if suppress_already_marked:
                    continue
                if should_suppress(program_id, semester_id, subject_id, today, user_id):
                    logger.info(f"[scan_batch_from_images] suppressing duplicate already_marked for user={user_id} session={program_id}/{semester_id}/{subject_id}/{today}")
                    continue
                mark_notified(program_id, semester_id, subject_id, today, user_id)
                results.append(
                    ScanMatchResult(
                        user_id=user_id,
                        user_name=user_name,
                        confidence=confidence,
                        status="already_marked",
                        attendance=AttendanceMapper.to_response(existing),
                        box=box,
                        landmarks=landmarks,
                    )
                )
            else:
                dto = AttendanceCreateRequestDto(
                    user_id=user_id,
                    subject_id=subject_id,
                    date=today,
                    time=datetime.now().time(),
                    status=scan_status,
                    confidence=confidence,
                )
                record = AttendanceMapper.to_entity(dto)
                new_records.append((record, user_name, confidence, box, landmarks))
                results.append(ScanMatchResult(status="pending"))

        if new_records:
            with UnitOfWork(db) as uow:
                for record, _, _, _, _ in new_records:
                    self._repo.add(db, record)
                uow.commit()
            idx = 0
            for i, r in enumerate(results):
                if r.status == "pending":
                    record, user_name, confidence, box, landmarks = new_records[idx]
                    att = AttendanceMapper.to_response(record)
                    results[i] = ScanMatchResult(
                        user_id=cast(UUID, record.user_id),
                        user_name=user_name,
                        confidence=confidence,
                        status="matched",
                        attendance=att,
                        box=box,
                        landmarks=landmarks,
                    )
                    idx += 1
            self._notify_late_scan_db(db, [(r[0], r[1], r[2]) for r in new_records], program_id, semester_id)

        return FaceScanBatchResponseDto(results=results)

    def _notify_late_scan_db(self, db: Session, new_records: List[BatchRecord], program_id: UUID, semester_id: UUID) -> None:
        for record, _, _ in new_records:
            status = cast(str, getattr(record, "status", ""))
            if status in ("absent", "late"):
                self._notify_parent(
                    db,
                    cast(UUID, record.user_id),
                    cast(UUID, record.subject_id),
                    record.date,
                    record.time,
                    status,
                    program_id,
                    semester_id,
                )

    def _create_attendance(self, db: Session, user_id: UUID, subject_id: UUID, distance: float, program_id: Optional[UUID] = None, semester_id: Optional[UUID] = None) -> AttendanceResponseDto:
        now = datetime.now()
        status = "present"
        if program_id is not None and semester_id is not None:
            status = self._get_scan_status(db, program_id, semester_id, subject_id)
        dto = AttendanceCreateRequestDto(
            user_id=user_id,
            subject_id=subject_id,
            date=now.date(),
            time=now.time(),
            status=status,
            confidence=round(1.0 - distance, 4),
        )
        record = AttendanceMapper.to_entity(dto)
        with UnitOfWork(db) as uow:
            self._repo.add(db, record)
            uow.commit()
        return AttendanceMapper.to_response(record)

    def ensure_session_for_date(
        self, db: Session, program_id: UUID, semester_id: UUID, subject_id: UUID,
        session_date: date, teacher_id: UUID,
    ) -> None:
        """Shared diary page per class-day: manual and capture flows reuse one session.

        If a session already exists for (program, semester, subject, date) — from
        capture or an earlier manual mark — leave it untouched. Otherwise validate
        the curriculum triple and insert a completed marker session so total class
        days count the date immediately.
        """
        existing = self._session_repo.get_by_program_semester_subject_date(
            db, program_id, semester_id, subject_id, session_date,
        )
        if existing is not None:
            return
        from app.modules.program_semester_subject.ProgramSemesterSubjectRepository import ProgramSemesterSubjectRepository

        mapping = ProgramSemesterSubjectRepository().get_by_triple(db, program_id, semester_id, subject_id)
        if not mapping:
            raise BadRequestException("Subject is not part of this program and semester. Map it in the program curriculum first.")
        from app.modules.class_session.ClassSession import ClassSession

        now = datetime.now()
        marker = ClassSession(
            program_id=program_id,
            semester_id=semester_id,
            subject_id=subject_id,
            teacher_id=teacher_id,
            date=session_date,
            topic=None,
            started_at=now,
            ended_at=now,
        )
        with UnitOfWork(db) as uow:
            self._session_repo.add(db, marker)
            uow.commit()

    def create(self, db: Session, payload: AttendanceCreateRequestDto, marked_by: Optional[UUID] = None) -> AttendanceResponseDto:
        # Block if holiday for that program/date
        prog_for_check = getattr(payload, "program_id", None)
        if prog_for_check is None:
            try:
                u = self._auth_repo.get_by_id(db, payload.user_id)
                prog_for_check = getattr(u, "program_id", None) if u else None
            except Exception:
                prog_for_check = None
        try:
            self._assert_not_holiday(db, prog_for_check, payload.date)
        except BadRequestException:
            raise
        except Exception:
            pass
        existing = self._repo.get_by_user_and_date_and_subject(db, payload.user_id, payload.date, payload.subject_id)

        if existing is not None:

            user = self._auth_repo.get_by_id(db, payload.user_id)
            subject = self._subject_repo.get_by_id(db, payload.subject_id)
            user_label = (
                cast(Optional[str], getattr(user, "full_name", None))
                or (cast(Optional[str], getattr(user, "username", None)) if user is not None else None)
                or str(payload.user_id)
            )
            subject_label = cast(Optional[str], getattr(subject, "name", None)) if subject is not None else str(payload.subject_id)
            raise ConflictException(
                f"Attendance already recorded for {user_label} on {payload.date} for subject {subject_label}"
            )
        
        status = payload.status
        logger.info(f"[create] payload: program_id={payload.program_id}, semester_id={payload.semester_id}, subject_id={payload.subject_id}, status={status}")

        if status != "absent" and payload.program_id is not None and payload.semester_id is not None:
            scan_status = self._get_scan_status(db, payload.program_id, payload.semester_id, payload.subject_id)
            logger.info(f"[create] scan_status={scan_status}, elapsed check with program={payload.program_id}, semester={payload.semester_id}")
            if scan_status == "late":
                status = "late"
        logger.info(f"[create] final status={status}")
        # Shared session: manual mark creates the class-day page if capture didn't.
        # Program/semester fall back to the student's enrollment when not provided.
        try:
            stu_for_session = self._auth_repo.get_by_id(db, payload.user_id)
        except Exception:
            stu_for_session = None
        sess_program = payload.program_id or (getattr(stu_for_session, "program_id", None) if stu_for_session else None)
        sess_semester = payload.semester_id or (getattr(stu_for_session, "semester_id", None) if stu_for_session else None)
        if sess_program is not None and sess_semester is not None and marked_by is not None:
            self.ensure_session_for_date(
                db, cast(UUID, sess_program), cast(UUID, sess_semester),
                payload.subject_id, payload.date, marked_by,
            )
        # Deleted = gone: fresh INSERT allowed via partial unique index.
        record = AttendanceMapper.to_entity(payload)
        setattr(record, "status", status)
        # Check if approved day-leave exists for this date -> mark excused (exclude from at-risk)
        is_excused = False
        if status == "absent":
            try:
                from app.modules.leave.LeaveRequest import LeaveRequest
                excused = db.query(LeaveRequest).filter(
                    LeaveRequest.student_id == payload.user_id,
                    LeaveRequest.start_date <= payload.date,
                    LeaveRequest.end_date >= payload.date,
                    LeaveRequest.status == "approved",
                    LeaveRequest.is_deleted == False
                ).first()
                if excused:
                    is_excused = True
            except Exception:
                pass
        setattr(record, "is_excused", is_excused)
        with UnitOfWork(db) as uow:
            self._repo.add(db, record)
            uow.commit()
            
        if status in ("absent", "late"):
            self._notify_parent(db, cast(UUID, record.user_id), cast(UUID, record.subject_id), record.date, record.time, status, payload.program_id, payload.semester_id)
        return AttendanceMapper.to_response(record)

    def update(self, db: Session, record_id: UUID, payload: AttendanceUpdateRequestDto) -> AttendanceResponseDto:
        record = self._repo.get_by_id(db, record_id)
        if record is None:
            raise NotFoundException(f"Attendance record with id {record_id} not found")
        record = AttendanceMapper.to_updated_entity(record, payload)
        with UnitOfWork(db) as uow:
            self._repo.update(db, record)
            uow.commit()
        status = cast(str, getattr(record, "status", ""))
        if status in ("absent", "late"):
            self._notify_parent(db, cast(UUID, record.user_id), cast(UUID, record.subject_id), record.date, record.time, status)
        return AttendanceMapper.to_response(record)

    def _notify_parent(
        self, db: Session, user_id: UUID, subject_id: UUID,
        mark_date: date, mark_time: Optional[time],
        status: str, program_id: Optional[UUID] = None, semester_id: Optional[UUID] = None,
    ) -> None:
        student_name = "student"
        subject_name = "the subject"
        time_str = mark_time.strftime("%H:%M") if mark_time is not None else "-"
        # Resolve names early for in-app notification regardless of parent email
        try:
            user = self._auth_repo.get_by_id(db, user_id)
            if user is None:
                logger.info("[notify_parent] student not found, skipped")
                return
            student_name = cast(Optional[str], user.full_name) or cast(str, user.username)
            subject = self._subject_repo.get_by_id(db, subject_id)
            subject_name = cast(Optional[str], subject.name) if subject is not None else "the subject"
            time_str = mark_time.strftime("%H:%M") if mark_time is not None else "-"
        except Exception:
            pass
        # Try email to parent if available
        try:
            user = self._auth_repo.get_by_id(db, user_id)
            if user is None:
                logger.info("[notify_parent] student not found, skipped email")
            else:
                parent_email = cast(Optional[str], getattr(user, "parent_email", None))
                student_name_mail = cast(Optional[str], user.full_name) or cast(str, user.username)
                if not parent_email:
                    logger.info(f"[notify_parent] no parent email for {student_name_mail}, skipped email")
                else:
                    subject_obj = self._subject_repo.get_by_id(db, subject_id)
                    subject_name_mail = cast(Optional[str], subject_obj.name) if subject_obj is not None else "the subject"
                    pid = program_id or cast(Optional[UUID], user.program_id)
                    sid = semester_id or cast(Optional[UUID], user.semester_id)
                    program_name: Optional[str] = None
                    semester_name: Optional[str] = None
                    if pid is not None:
                        from app.modules.program.ProgramRepository import ProgramRepository
                        program = ProgramRepository().get_by_id(db, pid)
                        program_name = cast(Optional[str], program.name) if program is not None else None
                    if sid is not None:
                        from app.modules.semester.SemesterRepository import SemesterRepository
                        semester = SemesterRepository().get_by_id(db, sid)
                        semester_name = cast(Optional[str], semester.name) if semester is not None else None
                    context = {
                        "student_name": student_name_mail,
                        "username": user.username,
                        "subject_name": subject_name_mail,
                        "date": str(mark_date),
                        "time": time_str,
                        "program_name": program_name,
                        "semester_name": semester_name,
                        "institution": "AttendAI",
                    }
                    label = "Absence" if status == "absent" else "Late"
                    fallback_subject = f"{label} Notification - {student_name_mail}"
                    fallback_body = (
                        "Dear Parent/Guardian,\n\n"
                        f"This is to inform you that {student_name_mail} was marked {status} for "
                        f"{subject_name_mail} on {mark_date} at {time_str}.\n\n"
                        "If you have any questions, please contact the institution.\n\n"
                        "Regards,\nAttendAI"
                    )
                    from app.modules.email_template.EmailTemplateService import EmailTemplateService
                    from app.modules.email_template.EmailTasks import send_email_background
                    subject, body = EmailTemplateService().render_typed(db, status, context, fallback_subject, fallback_body)
                    send_email_background(parent_email, subject, body, kind=status)
                    logger.info(f"[notify_parent] {status} email queued to {parent_email} for {student_name_mail}")
        except Exception as ex:
            logger.error(f"[notify_parent] failed to send {status} email for user {user_id}: {ex}")
            logger.exception(ex)
        # Always create in-app notification for student (regardless of parent email)
        try:
            from app.modules.notification.NotificationService import NotificationService
            notif_title = f"{status.title()} — {subject_name} {mark_date}"
            notif_body = f"You were marked {status} for {subject_name} on {mark_date} at {time_str}."
            NotificationService().create_for_user(db, user_id, notif_title, notif_body, status, "/my-attendance")
            logger.info(f"[notify_parent] in-app {status} notification created for {student_name}")
        except Exception as ex:
            logger.warning(f"[notify_parent] in-app notification failed for {user_id}: {ex}")

    def delete(self, db: Session, record_id: UUID) -> None:
        record = self._repo.get_by_id(db, record_id)
        if record is None:
            raise NotFoundException(f"Attendance record with id {record_id} not found")
        with UnitOfWork(db) as uow:
            self._repo.soft_delete(db, record)
            uow.commit()

    def get_summary(
        self, db: Session, program_id: UUID, semester_id: UUID, subject_id: UUID,
        start_date: date, end_date: date,
    ) -> AttendanceSummaryResponseDto:
        from app.modules.program.ProgramRepository import ProgramRepository
        from app.modules.semester.SemesterRepository import SemesterRepository

        total_days = self._session_repo.count_ended_by_program_semester_subject_date_range(
            db, program_id, semester_id, subject_id, start_date, end_date,
        )
        # Subtract holidays (institute-wide + program-specific) overlapping range; handles distinct dates
        try:
            from app.modules.class_session.ClassSession import ClassSession as _CS
            holiday_count = self._holiday_repo.count_in_range(db, program_id, start_date, end_date)
            # Ensure holidays only subtract if they overlap with session dates
            # Get distinct session dates
            session_dates = set(
                r[0] for r in db.query(_CS.date).filter(
                    _CS.program_id == program_id,
                    _CS.semester_id == semester_id,
                    _CS.subject_id == subject_id,
                    _CS.date >= start_date,
                    _CS.date <= end_date,
                    _CS.ended_at != None,
                    _CS.is_deleted == False,
                ).all()
            )
            holiday_dates = self._holiday_repo.get_distinct_dates_in_range(db, program_id, start_date, end_date)
            overlapping = len(session_dates.intersection(holiday_dates))
            # Use overlapping count if sessions exist, otherwise holiday_count
            total_days = max(0, total_days - (overlapping if overlapping else min(holiday_count, total_days)))
        except Exception as ex:
            logger.warning(f"[get_summary] holiday subtraction skipped: {ex}")

        program = ProgramRepository().get_by_id(db, program_id)
        semester = SemesterRepository().get_by_id(db, semester_id)
        subject = self._subject_repo.get_by_id(db, subject_id)

        students = self._auth_repo.get_by_program_semester(db, program_id, semester_id)
        records = self._repo.get_by_date_range_with_filters(
            db, start_date, end_date, program_id, semester_id, subject_id,
        )

        record_map: dict[UUID, dict[str, int]] = {}
        for r in records:
            uid = cast(UUID, r.user_id)
            if uid not in record_map:
                record_map[uid] = {"present": 0, "late": 0, "absent": 0}
            status = cast(str, r.status).lower()
            if status in ("present", "late", "absent"):
                record_map[uid][status] = record_map[uid].get(status, 0) + 1

        student_summaries = []
        for student in students:
            student_id = cast(UUID, student.id)
            student_name = cast(Optional[str], student.full_name) or cast(str, student.username)
            counts = record_map.get(student_id, {"present": 0, "late": 0, "absent": 0})
            present = counts["present"]
            late = counts["late"]
            absent = max(0, total_days - present - late)
            percentage = round(((present + late) / total_days * 100) if total_days > 0 else 0, 1)
            student_summaries.append(AttendanceSummaryDto(
                user_id=student_id,
                user_name=student_name,
                total_days=total_days,
                present_days=present,
                late_days=late,
                absent_days=absent,
                percentage=percentage,
            ))

        program_name = cast(Optional[str], program.name) if program is not None else None
        semester_name = cast(Optional[str], semester.name) if semester is not None else None
        subject_name = cast(Optional[str], subject.name) if subject is not None else None

        return AttendanceSummaryResponseDto(
            program_id=program_id,
            program_name=program_name,
            semester_id=semester_id,
            semester_name=semester_name,
            subject_id=subject_id,
            subject_name=subject_name,
            start_date=start_date,
            end_date=end_date,
            total_class_days=total_days,
            students=student_summaries,
        )

    def export_history_xlsx(self, db: Session, program_id: UUID, semester_id: UUID, subject_id: UUID, start_date: date, end_date: date) -> bytes:
        import io
        from openpyxl import Workbook
        from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
        from openpyxl.utils import get_column_letter

        summary = self.get_summary(db, program_id, semester_id, subject_id, start_date, end_date)

        wb = Workbook()
        ws = wb.active
        ws.title = "Attendance History"

        header_fill = PatternFill(start_color="4F46E5", end_color="4F46E5", fill_type="solid")
        header_font = Font(color="FFFFFF", bold=True, size=10)
        title_font = Font(color="4F46E5", bold=True, size=14)
        thin_border = Border(left=Side(style='thin', color='CBD5E1'), right=Side(style='thin', color='CBD5E1'), top=Side(style='thin', color='CBD5E1'), bottom=Side(style='thin', color='CBD5E1'))

        ws['A1'] = "AttendAI — Attendance History"
        ws['A1'].font = title_font
        ws['A2'] = f"Program: {summary.program_name or '—'} | Semester: {summary.semester_name or '—'} | Subject: {summary.subject_name or '—'} | Date: {summary.start_date} to {summary.end_date} | Class Days: {summary.total_class_days} | Generated {date.today().isoformat()}"
        ws['A2'].font = Font(color="475569", size=9, italic=True)
        ws.merge_cells('A2:G2')

        headers = ["Student Name", "Student ID", "Total Days", "Present", "Late", "Absent", "Percentage %"]
        for col, h in enumerate(headers, start=1):
            c = ws.cell(row=4, column=col, value=h)
            c.fill = header_fill
            c.font = header_font
            c.alignment = Alignment(horizontal='center', vertical='center')
            c.border = thin_border

        for r, stu in enumerate(summary.students, start=5):
            row = [stu.user_name, str(stu.user_id), stu.total_days, stu.present_days, stu.late_days, stu.absent_days, stu.percentage]
            for col, val in enumerate(row, start=1):
                c = ws.cell(row=r, column=col, value=val)
                c.border = thin_border
                c.alignment = Alignment(horizontal='center', vertical='center')
                if col == 7 and isinstance(val, (int, float)):
                    if val < 50:
                        c.fill = PatternFill(start_color="FEE2E2", end_color="FEE2E2", fill_type="solid")
                    elif val < 75:
                        c.fill = PatternFill(start_color="FEF3C7", end_color="FEF3C7", fill_type="solid")

        for col in range(1, 8):
            ws.column_dimensions[get_column_letter(col)].width = 16
        ws.column_dimensions['A'].width = 24
        ws.column_dimensions['B'].width = 20
        ws.freeze_panes = 'A5'
        ws.auto_filter.ref = f"A4:G{len(summary.students)+4}" if summary.students else "A4:G4"

        # Summary row
        if summary.students:
            r = len(summary.students) + 6
            ws[f'A{r}'] = f"Total Students: {len(summary.students)}"
            ws[f'A{r}'].font = Font(bold=True, color="4F46E5")

        buf = io.BytesIO()
        wb.save(buf)
        buf.seek(0)
        return buf.getvalue()
