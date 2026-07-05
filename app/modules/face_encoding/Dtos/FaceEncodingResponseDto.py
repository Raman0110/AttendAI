from datetime import datetime
from typing import List, Optional
from uuid import UUID

from pydantic import BaseModel


class FaceEncodingResponseDto(BaseModel):
    id: UUID
    user_id: UUID
    user_name: Optional[str] = None
    encoding: List[float]
    image_count: int
    created_at: datetime
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True
