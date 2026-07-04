from typing import Optional
from pydantic import BaseModel


class DashboardSummaryDto(BaseModel):
    total_students: int
    total_enrolled_faces: int
    today_present: int
    today_absent: int
    today_total: int
    attendance_percentage: Optional[float] = None
