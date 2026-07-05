from typing import List

from pydantic import BaseModel, Field


class FaceScanRequestDto(BaseModel):
    encoding: List[float] = Field(..., min_length=128, max_length=128)
