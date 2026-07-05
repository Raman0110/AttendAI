import math
from typing import List, Optional, Tuple
from uuid import UUID
from uuid import UUID
from datetime import date, datetime

from sqlalchemy.orm import Session

from app.core.exceptions import NotFoundException
from app.core.unit_of_work import UnitOfWork
from app.modules.attendance.Contracts.IAttendanceService import IAttendanceService
from app.modules.attendance.Contracts.IAttendanceRepository import IAttendanceRepository
from app.modules.attendance.Dtos.AttendanceRequestDto import AttendanceCreateRequestDto, AttendanceUpdateRequestDto
from app.modules.attendance.Dtos.AttendanceResponseDto import AttendanceResponseDto
from app.modules.attendance.Dtos.FaceScanBatchResponseDto import FaceScanBatchResponseDto, ScanMatchResult
from app.modules.attendance.Mappers.AttendanceMapper import AttendanceMapper
from app.modules.attendance.AttendanceRepository import AttendanceRepository
from app.modules.face_encoding.FaceEncodingRepository import FaceEncodingRepository

MATCH_THRESHOLD = 0.6


def _euclidean_distance(a: List[float], b: List[float]) -> float:
    return math.sqrt(sum((x - y) ** 2 for x, y in zip(a, b)))


def _find_best_match(
    encoding: List[float],
    stored_encodings: list,
    threshold: float = MATCH_THRESHOLD,
) -> Tuple[Optional[UUID], float, Optional[str]]:
    best_id: Optional[UUID] = None
    best_dist = float("inf")
    best_name: Optional[str] = None
    for fe in stored_encodings:
        if fe.encoding:
            dist = _euclidean_distance(encoding, fe.encoding)
            if dist < best_dist:
                best_dist = dist
                best_id = fe.user_id
                best_name = fe.user.full_name if fe.user else None
    if best_id is not None and best_dist < threshold:
        return best_id, best_dist, best_name
    return None, best_dist, None


class AttendanceService(IAttendanceService):

    def __init__(self):
        self._repo: IAttendanceRepository = AttendanceRepository()
        self._face_repo = FaceEncodingRepository()

    def get_by_user(self, db: Session, user_id: UUID) -> List[AttendanceResponseDto]:
        records = self._repo.get_by_user(db, user_id)
        return [AttendanceMapper.to_response(r) for r in records]

    def get_by_id(self, db: Session, record_id: UUID) -> AttendanceResponseDto:
        record = self._repo.get_by_id(db, record_id)
        if not record:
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
    ) -> List[AttendanceResponseDto]:
        records = self._repo.get_by_date_with_filters(db, date, program_id, semester_id)
        return [AttendanceMapper.to_response(r) for r in records]

    def scan_one(self, db: Session, encoding: List[float]) -> AttendanceResponseDto:
        all_encodings = self._face_repo.get_all_active(db)
        if not all_encodings:
            raise NotFoundException("No face encodings registered in the system")

        matched_user_id, distance, _ = _find_best_match(encoding, all_encodings, MATCH_THRESHOLD)
        if matched_user_id is None:
            raise NotFoundException("Face not recognized")

        existing = self._repo.get_by_user_and_date(db, matched_user_id, datetime.now().date())
        if existing:
            return AttendanceMapper.to_response(existing)

        return self._create_attendance(db, matched_user_id, distance)

    def scan_batch(self, db: Session, encodings: List[List[float]]) -> FaceScanBatchResponseDto:
        all_encodings = self._face_repo.get_all_active(db)
        results: List[ScanMatchResult] = []

        if not all_encodings:
            for _ in encodings:
                results.append(ScanMatchResult(status="unrecognized"))
            return FaceScanBatchResponseDto(results=results)

        today = datetime.now().date()
        new_records: List[tuple] = []

        for enc in encodings:
            user_id, distance, user_name = _find_best_match(enc, all_encodings, MATCH_THRESHOLD)
            if user_id is None:
                results.append(ScanMatchResult(status="unrecognized"))
                continue

            confidence = round(1.0 - distance, 4)
            existing = self._repo.get_by_user_and_date(db, user_id, today)

            if existing:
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
                    date=today,
                    time=datetime.now().time(),
                    status="present",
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
                        user_id=record.user_id,
                        user_name=user_name,
                        confidence=confidence,
                        status="matched",
                        attendance=att,
                    )
                    idx += 1

        return FaceScanBatchResponseDto(results=results)

    def _create_attendance(self, db: Session, user_id: UUID, distance: float) -> AttendanceResponseDto:
        now = datetime.now()
        dto = AttendanceCreateRequestDto(
            user_id=user_id,
            date=now.date(),
            time=now.time(),
            status="present",
            confidence=round(1.0 - distance, 4),
        )
        record = AttendanceMapper.to_entity(dto)
        with UnitOfWork(db) as uow:
            self._repo.add(db, record)
            uow.commit()
        return AttendanceMapper.to_response(record)

    def create(self, db: Session, payload: AttendanceCreateRequestDto) -> AttendanceResponseDto:
        existing = self._repo.get_by_user_and_date(db, payload.user_id, payload.date)
        if existing:
            from app.core.exceptions import ConflictException
            raise ConflictException(
                f"Attendance already recorded for user {payload.user_id} on {payload.date}"
            )
        record = AttendanceMapper.to_entity(payload)
        with UnitOfWork(db) as uow:
            self._repo.add(db, record)
            uow.commit()
        return AttendanceMapper.to_response(record)

    def update(self, db: Session, record_id: UUID, payload: AttendanceUpdateRequestDto) -> AttendanceResponseDto:
        record = self._repo.get_by_id(db, record_id)
        if not record:
            raise NotFoundException(f"Attendance record with id {record_id} not found")
        record = AttendanceMapper.to_updated_entity(record, payload)
        with UnitOfWork(db) as uow:
            self._repo.update(db, record)
            uow.commit()
        return AttendanceMapper.to_response(record)

    def delete(self, db: Session, record_id: UUID) -> None:
        record = self._repo.get_by_id(db, record_id)
        if not record:
            raise NotFoundException(f"Attendance record with id {record_id} not found")
        with UnitOfWork(db) as uow:
            self._repo.soft_delete(db, record)
            uow.commit()
