from typing import List
from uuid import UUID

from pydantic import BaseModel


class BulkAssignSubjectsRequestDto(BaseModel):
    subject_ids: List[UUID]
