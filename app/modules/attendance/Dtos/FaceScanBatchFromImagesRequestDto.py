from typing import List

from pydantic import BaseModel


class FaceScanBatchFromImagesRequestDto(BaseModel):
    images: List[str]
