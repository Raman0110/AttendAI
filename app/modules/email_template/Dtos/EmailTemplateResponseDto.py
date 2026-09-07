from datetime import datetime
from typing import List, Optional
from uuid import UUID

from pydantic import BaseModel


class EmailTemplateResponseDto(BaseModel):
    id: UUID
    name: str
    template_type: str
    subject: str
    body: str
    is_active: bool
    created_at: datetime
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class SendEmailResultDto(BaseModel):
    sent: int = 0
    failed: int = 0
    recipients: int = 0
    errors: List[str] = []
    skipped: List[str] = []