import logging
from typing import List, Optional
from uuid import UUID
from datetime import date, datetime

from sqlalchemy.orm import Session

from app.core.exceptions import NotFoundException, ConflictException, BadRequestException
from app.core.unit_of_work import UnitOfWork
from app.modules.class_session.Contracts.IClassSessionService import IClassSessionService
from app.modules.class_session.Contracts.IClassSessionRepository import IClassSessionRepository
from app.modules.class_session.Dtos.ClassSessionRequestDto import ClassSessionCreateRequestDto, ClassSessionStartRequestDto
from app.modules.class_session.Dtos.ClassSessionResponseDto import ClassSessionResponseDto
from app.modules.class_session.Mappers.ClassSessionMapper import ClassSessionMapper
from app.modules.class_session.ClassSessionRepository import ClassSessionRepository
from app.modules.class_session.ClassSession import ClassSession

logger = logging.getLogger(__name__)


class ClassSessionService(IClassSessionService):

    def __init__(self):
        self._repo: IClassSessionRepository = ClassSessionRepository()
        try:
            from app.modules.holiday.HolidayRepository import HolidayRepository
            self._holiday_repo = HolidayRepository()
        except Exception:
            self._holiday_repo = None

    def _assert_curriculum(self, db: Session, program_id: UUID, semester_id: UUID, subject_id: UUID) -> None:
        from app.modules.program_semester_subject.ProgramSemesterSubjectRepository import ProgramSemesterSubjectRepository

        mapping = ProgramSemesterSubjectRepository().get_by_triple(db, program_id, semester_id, subject_id)
        if not mapping:
            raise BadRequestException("Subject is not part of this program and semester. Map it in the program curriculum first.")

    def create(self, db: Session, payload: ClassSessionCreateRequestDto, teacher_id: UUID) -> ClassSessionResponseDto:
        # Block if holiday for this program/date
        if self._holiday_repo is not None:
            try:
                dates = self._holiday_repo.get_distinct_dates_in_range(db, payload.program_id, payload.date, payload.date)
                if payload.date in dates:
                    raise BadRequestException(f"Cannot create session: {payload.date} is a holiday for this program.")
            except BadRequestException:
                raise
            except Exception as ex:
                logger.warning(f"[create] holiday check skipped: {ex}")
        self._assert_curriculum(db, payload.program_id, payload.semester_id, payload.subject_id)
        existing = self._repo.get_by_program_semester_subject_date(
            db, payload.program_id, payload.semester_id, payload.subject_id, payload.date,
        )
        if existing:
            raise ConflictException(f"Session already exists for this program/semester/subject on {payload.date}")

        # Deleted = gone: fresh INSERT allowed via partial unique index.
        entity = ClassSessionMapper.to_entity(payload, teacher_id=teacher_id)
        with UnitOfWork(db) as uow:
            self._repo.add(db, entity)
            uow.commit()
        return ClassSessionMapper.to_response(entity)

    def get_by_range(
        self, db: Session, program_id: UUID, semester_id: UUID,
        start_date: date, end_date: date,
    ) -> List[ClassSessionResponseDto]:
        sessions = self._repo.get_by_program_semester_date_range(db, program_id, semester_id, start_date, end_date)
        return [ClassSessionMapper.to_response(s) for s in sessions]

    def delete(self, db: Session, session_id: UUID) -> None:
        session = self._repo.get_by_id(db, session_id)
        if not session:
            raise NotFoundException(f"Class session with id {session_id} not found")
        with UnitOfWork(db) as uow:
            self._repo.soft_delete(db, session)
            uow.commit()

    def count_sessions(
        self, db: Session, program_id: UUID, semester_id: UUID,
        start_date: date, end_date: date,
    ) -> int:
        return self._repo.count_by_program_semester_date_range(db, program_id, semester_id, start_date, end_date)

    def start_session(
        self, db: Session, payload: ClassSessionStartRequestDto, teacher_id: UUID,
    ) -> ClassSessionResponseDto:
        now = datetime.now()
        # Block if holiday today for this program
        if self._holiday_repo is not None:
            try:
                from datetime import date as _d
                dates = self._holiday_repo.get_distinct_dates_in_range(db, payload.program_id, now.date(), now.date())
                if now.date() in dates:
                    raise BadRequestException(f"Cannot start session: {now.date()} is a holiday for this program.")
            except BadRequestException:
                raise
            except Exception as ex:
                logger.warning(f"[start_session] holiday check skipped: {ex}")
        self._assert_curriculum(db, payload.program_id, payload.semester_id, payload.subject_id)
        existing = self._repo.get_by_program_semester_subject_date(
            db, payload.program_id, payload.semester_id, payload.subject_id, now.date(),
        )
        # Clear already-marked cache for this session when (re)starting - fresh toasts
        try:
            from app.modules.attendance.AlreadyMarkedCache import clear
            clear(payload.program_id, payload.semester_id, payload.subject_id, now.date())
        except Exception:
            pass
        if existing:
            if existing.ended_at is None:
                return ClassSessionMapper.to_response(existing)
            existing.ended_at = None
            existing.started_at = now
            with UnitOfWork(db) as uow:
                self._repo.update(db, existing)
                uow.commit()
            return ClassSessionMapper.to_response(existing)

        # Deleted = gone: fresh INSERT allowed via partial unique index.
        entity = ClassSession(
            program_id=payload.program_id,
            semester_id=payload.semester_id,
            subject_id=payload.subject_id,
            teacher_id=teacher_id,
            date=now.date(),
            topic=None,
            started_at=now,
            ended_at=None,
        )
        with UnitOfWork(db) as uow:
            self._repo.add(db, entity)
            uow.commit()
        return ClassSessionMapper.to_response(entity)

    def end_session(self, db: Session, session_id: UUID) -> Optional[ClassSessionResponseDto]:
        session = self._repo.get_by_id(db, session_id)
        if not session:
            raise NotFoundException(f"Class session with id {session_id} not found")
        if session.ended_at is not None:
            raise BadRequestException("Session already ended")
        now = datetime.now()
        session.ended_at = now
        with UnitOfWork(db) as uow:
            self._repo.update(db, session)
            uow.commit()
        # Clear cache when session ends - next session will get fresh toasts
        try:
            from app.modules.attendance.AlreadyMarkedCache import clear
            clear(session.program_id, session.semester_id, session.subject_id, session.date)
        except Exception:
            pass
        return ClassSessionMapper.to_response(session)

    def get_active_session(
        self, db: Session, program_id: UUID, semester_id: UUID, subject_id: UUID, session_date: date,
    ) -> Optional[ClassSessionResponseDto]:
        session = self._repo.get_active(db, program_id, semester_id, subject_id, session_date)
        if not session:
            return None
        return ClassSessionMapper.to_response(session)

    def count_ended_sessions(
        self, db: Session, program_id: UUID, semester_id: UUID, subject_id: UUID,
        start_date: date, end_date: date,
    ) -> int:
        return self._repo.count_ended_by_program_semester_subject_date_range(
            db, program_id, semester_id, subject_id, start_date, end_date,
        )
