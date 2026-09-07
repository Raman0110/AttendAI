from typing import List, Literal, Optional
from uuid import UUID

from pydantic import BaseModel, Field


class EmailTemplateCreateRequestDto(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    template_type: str = Field(..., min_length=1, max_length=50)
    subject: str = Field(..., min_length=1, max_length=500)
    body: str = Field(..., min_length=1)
    is_active: bool = True


class EmailTemplateUpdateRequestDto(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    template_type: Optional[str] = Field(None, min_length=1, max_length=50)
    subject: Optional[str] = Field(None, min_length=1, max_length=500)
    body: Optional[str] = Field(None, min_length=1)
    is_active: Optional[bool] = None


class ClassIdDto(BaseModel):
    program_id: UUID
    semester_id: UUID


class RecipientScopeDto(BaseModel):
    scope: Literal["all_students", "program", "semester", "custom", "classes"] = "all_students"
    program_id: Optional[UUID] = None
    semester_id: Optional[UUID] = None
    user_ids: Optional[List[UUID]] = Field(None, max_length=500)
    class_ids: Optional[List[ClassIdDto]] = Field(None, max_length=500)


class SendEmailRequestDto(BaseModel):
    template_id: UUID
    recipients: RecipientScopeDto


class SendNoticeRequestDto(BaseModel):
    subject: str = Field(..., min_length=1, max_length=500)
    body: str = Field(..., min_length=1)
    recipients: RecipientScopeDto