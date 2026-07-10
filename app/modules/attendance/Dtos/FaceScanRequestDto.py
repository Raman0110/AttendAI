from typing import List
from uuid import UUID

from pydantic import BaseModel, Field


class FaceScanRequestDto(BaseModel):
    encoding: List[float] = Field(..., min_length=128, max_length=128)
    subject_id: UUID
