from typing import List, Optional
from uuid import UUID

from pydantic import BaseModel, Field


class FaceEncodingCreateRequestDto(BaseModel):
    user_id: UUID
    encoding: Optional[List[float]] = Field(None, min_length=128, max_length=128)
    image_count: Optional[int] = 1


class FaceEncodingCreateFromImageRequestDto(BaseModel):
    user_id: UUID
    image_base64: str
    image_count: Optional[int] = 1


class FaceEncodingUpdateRequestDto(BaseModel):
    encoding: Optional[List[float]] = Field(None, min_length=128, max_length=128)
    image_count: Optional[int] = None
