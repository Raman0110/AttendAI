from abc import ABC, abstractmethod
from typing import List, Optional
from uuid import UUID

from sqlalchemy.orm import Session

from app.modules.face_encoding.Dtos.FaceEncodingResponseDto import FaceEncodingResponseDto
from app.modules.face_encoding.Dtos.FaceEncodingRequestDto import FaceEncodingCreateRequestDto, FaceEncodingCreateFromImageRequestDto, FaceEncodingUpdateRequestDto


class IFaceEncodingService(ABC):

    @abstractmethod
    def get_by_user(self, db: Session, user_id: UUID) -> List[FaceEncodingResponseDto]:
        pass

    @abstractmethod
    def get_by_id(self, db: Session, encoding_id: UUID) -> FaceEncodingResponseDto:
        pass

    @abstractmethod
    def create(self, db: Session, payload: FaceEncodingCreateRequestDto) -> FaceEncodingResponseDto:
        pass

    @abstractmethod
    def create_from_image(self, db: Session, payload: FaceEncodingCreateFromImageRequestDto) -> FaceEncodingResponseDto:
        pass

    @abstractmethod
    def update(self, db: Session, encoding_id: UUID, payload: FaceEncodingUpdateRequestDto) -> FaceEncodingResponseDto:
        pass

    @abstractmethod
    def delete(self, db: Session, encoding_id: UUID) -> None:
        pass
