from typing import List

from pydantic import BaseModel


class FaceScanBatchRequestDto(BaseModel):
    encodings: List[List[float]]
