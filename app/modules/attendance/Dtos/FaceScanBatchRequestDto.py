from typing import List
from uuid import UUID

from pydantic import BaseModel


class FaceScanBatchRequestDto(BaseModel):
    encodings: List[List[float]]
    program_id: UUID
    semester_id: UUID
    subject_id: UUID
    suppress_already_marked: bool = False
