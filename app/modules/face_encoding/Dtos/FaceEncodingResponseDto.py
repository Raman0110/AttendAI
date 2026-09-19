from datetime import datetime
from typing import List, Optional
from uuid import UUID

from pydantic import BaseModel


class FaceEncodingResponseDto(BaseModel):
    id: UUID
    user_id: UUID
    user_name: Optional[str] = None
    encoding: Optional[List[float]] = None
    embedding_512: Optional[List[float]] = None
    detection_box: Optional[List[float]] = None
    detection_score: Optional[float] = None
    image_count: int
    pose_label: Optional[str] = None
    created_at: datetime
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True
