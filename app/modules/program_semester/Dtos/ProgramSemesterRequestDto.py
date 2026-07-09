from typing import List
from uuid import UUID

from pydantic import BaseModel


class BulkAssignSemestersRequestDto(BaseModel):
    semester_ids: List[UUID]