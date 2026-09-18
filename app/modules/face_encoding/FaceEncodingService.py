from typing import List
from uuid import UUID

from sqlalchemy.orm import Session

from app.core.exceptions import NotFoundException, BadRequestException
from app.core.face_analyzer import FaceAnalyzer
from app.core.unit_of_work import UnitOfWork
from app.modules.face_encoding.Contracts.IFaceEncodingService import IFaceEncodingService
from app.modules.face_encoding.Contracts.IFaceEncodingRepository import IFaceEncodingRepository
from app.modules.face_encoding.Dtos.FaceEncodingRequestDto import FaceEncodingCreateRequestDto, FaceEncodingCreateFromImageRequestDto, FaceEncodingUpdateRequestDto
from app.modules.face_encoding.Dtos.FaceEncodingResponseDto import FaceEncodingResponseDto
from app.modules.face_encoding.Mappers.FaceEncodingMapper import FaceEncodingMapper
from app.modules.face_encoding.FaceEncodingRepository import FaceEncodingRepository


class FaceEncodingService(IFaceEncodingService):

    def __init__(self):
        self._repo: IFaceEncodingRepository = FaceEncodingRepository()

    def get_by_user(self, db: Session, user_id: UUID) -> List[FaceEncodingResponseDto]:
        encodings = self._repo.get_by_user(db, user_id)
        return [FaceEncodingMapper.to_response(e) for e in encodings]

    def get_by_id(self, db: Session, encoding_id: UUID) -> FaceEncodingResponseDto:
        encoding = self._repo.get_by_id(db, encoding_id)
        if not encoding:
            raise NotFoundException(f"Face encoding with id {encoding_id} not found")
        return FaceEncodingMapper.to_response(encoding)

    def create(self, db: Session, payload: FaceEncodingCreateRequestDto) -> FaceEncodingResponseDto:
        encoding = FaceEncodingMapper.to_entity(payload)
        with UnitOfWork(db) as uow:
            self._repo.add(db, encoding)
            uow.commit()
        return FaceEncodingMapper.to_response(encoding)

    def create_from_image(self, db: Session, payload: FaceEncodingCreateFromImageRequestDto) -> FaceEncodingResponseDto:
        analyzer = FaceAnalyzer.get_instance()
        result = analyzer.extract(payload.image_base64)
        if result is None:
            raise BadRequestException("No face detected in the image")
        if not result.get("is_real", True):
            raise BadRequestException("Spoof detected — please use real face")

        embedding = result["embedding"]
        box = result["box"]
        score = result["det_score"]

        encoding = FaceEncodingMapper.to_entity_from_image(payload, embedding, box, score)
        with UnitOfWork(db) as uow:
            self._repo.add(db, encoding)
            uow.commit()
        return FaceEncodingMapper.to_response(encoding)

    def update(self, db: Session, encoding_id: UUID, payload: FaceEncodingUpdateRequestDto) -> FaceEncodingResponseDto:
        encoding = self._repo.get_by_id(db, encoding_id)
        if not encoding:
            raise NotFoundException(f"Face encoding with id {encoding_id} not found")

        encoding = FaceEncodingMapper.to_updated_entity(encoding, payload)
        with UnitOfWork(db) as uow:
            self._repo.update(db, encoding)
            uow.commit()
        return FaceEncodingMapper.to_response(encoding)

    def delete(self, db: Session, encoding_id: UUID) -> None:
        encoding = self._repo.get_by_id(db, encoding_id)
        if not encoding:
            raise NotFoundException(f"Face encoding with id {encoding_id} not found")
        with UnitOfWork(db) as uow:
            self._repo.soft_delete(db, encoding)
            uow.commit()
