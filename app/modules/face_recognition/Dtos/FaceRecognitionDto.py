from typing import List, Optional
from uuid import UUID

from pydantic import BaseModel


class DetectedFaceDto(BaseModel):
    bounding_box: List[int]
    encoding: Optional[List[float]] = None


class MatchResultDto(BaseModel):
    student_id: Optional[UUID] = None
    student_name: Optional[str] = None
    confidence: Optional[float] = None
    is_known: bool = False


class FaceRecognitionRequestDto(BaseModel):
    image: str


class FaceRecognitionResultDto(BaseModel):
    total_faces_detected: int
    matches: List[MatchResultDto]
