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
    pose_label: Optional[str] = Field(None, pattern=r"^(front|left|right|up|down)$", description="Pose angle: front/left/right/up/down")


class FaceEncodingUpdateRequestDto(BaseModel):
    encoding: Optional[List[float]] = Field(None, min_length=128, max_length=128)
    image_count: Optional[int] = None


class FaceGuidanceRequestDto(BaseModel):
    image_base64: str
    expected_pose: Optional[str] = Field(None, pattern=r"^(front|left|right|up|down)$")


class FaceGuidanceResponseDto(BaseModel):
    pose_label: str
    guidance: str
    yaw: float
    pitch: float
    roll: float
    det_score: float
    box: Optional[List[float]] = None
    quality_pass: bool
