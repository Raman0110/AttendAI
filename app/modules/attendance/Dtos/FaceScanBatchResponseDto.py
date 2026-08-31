from typing import List, Optional
from uuid import UUID

from pydantic import BaseModel, Field

from app.modules.attendance.Dtos.AttendanceResponseDto import AttendanceResponseDto


class ScanMatchResult(BaseModel):
    user_id: Optional[UUID] = None
    user_name: Optional[str] = None
    confidence: Optional[float] = None
    attendance: Optional[AttendanceResponseDto] = None
    status: str = "unrecognized"
    box: Optional[List[float]] = None
    landmarks: Optional[List[List[float]]] = None


class FaceScanBatchResponseDto(BaseModel):
    results: List[ScanMatchResult] = Field(default_factory=list)
