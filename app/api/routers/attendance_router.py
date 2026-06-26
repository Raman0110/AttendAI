from typing import List
from uuid import UUID
from datetime import date
from fastapi import APIRouter, Depends, status, Query
from sqlalchemy.orm import Session
from app.api.services.attendance_service import AttendanceService
from app.core.database import get_db
from app.shared.api_response import ApiResponse
from app.shared.schemas.attendance_schema import (
    AttendanceCreate,
    AttendanceResponse,
    AttendanceUpdate
)

router = APIRouter(prefix="/attendance", tags=["Attendance"])
service = AttendanceService()

@router.get("/student/{student_id}", response_model=ApiResponse[List[AttendanceResponse]])
def get_by_student(student_id: UUID, db: Session = Depends(get_db)):
    records = service.get_by_student(db, student_id)
    return ApiResponse(data=records, message="Attendance records retrieved successfully")

@router.get("/date", response_model=ApiResponse[List[AttendanceResponse]])
def get_by_date(
    date: date = Query(..., description="Date in YYYY-MM-DD format"),
    db: Session = Depends(get_db)
):
    records = service.get_by_date(db, date)
    return ApiResponse(data=records, message=f"Attendance records for {date} retrieved successfully")

@router.get("/range", response_model=ApiResponse[List[AttendanceResponse]])
def get_by_date_range(
    start_date: date = Query(..., description="Start date in YYYY-MM-DD format"),
    end_date: date = Query(..., description="End date in YYYY-MM-DD format"),
    db: Session = Depends(get_db)
):
    records = service.get_by_date_range(db, start_date, end_date)
    return ApiResponse(
        data=records,
        message=f"Attendance records from {start_date} to {end_date} retrieved successfully"
    )

@router.get("/{record_id}", response_model=ApiResponse[AttendanceResponse])
def get_by_id(record_id: UUID, db: Session = Depends(get_db)):
    record = service.get_by_id(db, record_id)
    return ApiResponse(data=record, message="Attendance record retrieved successfully")

@router.post("", response_model=ApiResponse[AttendanceResponse], status_code=status.HTTP_201_CREATED)
def create(payload: AttendanceCreate, db: Session = Depends(get_db)):
    record = service.create(db, payload)
    return ApiResponse(data=record, message="Attendance record created successfully")

@router.put("/{record_id}", response_model=ApiResponse[AttendanceResponse])
def update(record_id: UUID, payload: AttendanceUpdate, db: Session = Depends(get_db)):
    record = service.update(db, record_id, payload)
    return ApiResponse(data=record, message="Attendance record updated successfully")

@router.delete("/{record_id}", response_model=ApiResponse[None], status_code=status.HTTP_200_OK)
def delete(record_id: UUID, db: Session = Depends(get_db)):
    service.delete(db, record_id)
    return ApiResponse(data=None, message="Attendance record deleted successfully")