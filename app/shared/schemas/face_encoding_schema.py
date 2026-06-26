from typing import List, Optional
from uuid import UUID
from datetime import datetime
from pydantic import BaseModel

class FaceEncodingBase(BaseModel):
    student_id: UUID
    encoding: List[float]  
    image_count: Optional[int] = 1

class FaceEncodingCreate(FaceEncodingBase):
    pass

class FaceEncodingUpdate(BaseModel):
    encoding: Optional[List[float]] = None
    image_count: Optional[int] = None

class FaceEncodingResponse(FaceEncodingBase):
    id: UUID
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True