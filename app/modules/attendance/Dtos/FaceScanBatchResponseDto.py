from typing import List, Optional
from uuid import UUID

from pydantic import BaseModel

from app.modules.attendance.Dtos.AttendanceResponseDto import AttendanceResponseDto


class ScanMatchResult(BaseModel):
    user_id: Optional[UUID] = None
    user_name: Optional[str] = None
    confidence: Optional[float] = None
    attendance: Optional[AttendanceResponseDto] = None
    status: str = "unrecognized"


class FaceScanBatchResponseDto(BaseModel):
    results: List[ScanMatchResult] = []
