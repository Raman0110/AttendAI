from datetime import date, datetime
from typing import Optional
from uuid import UUID
from pydantic import BaseModel, Field

class LeaveCreateRequestDto(BaseModel):
    subject_ids: list[UUID]
    start_date: date
    end_date: date
    leave_type: str = Field(pattern="^(sick|casual)$")
    reason: Optional[str] = Field(None, max_length=500)

class LeaveReviewRequestDto(BaseModel):
    status: str = Field(pattern="^(approved|rejected)$")
    remarks: Optional[str] = Field(None, max_length=500, description="Required when rejected")

class LeaveResponseDto(BaseModel):
    id: UUID
    student_id: UUID
    student_name: Optional[str] = None
    program_id: UUID
    semester_id: UUID
    subject_id: UUID
    subject_name: Optional[str] = None
    start_date: date
    end_date: date
    leave_type: str
    reason: Optional[str] = None
    status: str
    reviewed_by: Optional[UUID] = None
    review_remarks: Optional[str] = None
    created_at: datetime
    class Config:
        from_attributes = True
