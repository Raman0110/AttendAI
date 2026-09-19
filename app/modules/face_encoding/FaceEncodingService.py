from typing import List
from uuid import UUID

from sqlalchemy.orm import Session

from app.core.exceptions import NotFoundException, BadRequestException
from app.core.face_analyzer import FaceAnalyzer
from app.core.unit_of_work import UnitOfWork
from app.modules.face_encoding.Contracts.IFaceEncodingService import IFaceEncodingService
from app.modules.face_encoding.Contracts.IFaceEncodingRepository import IFaceEncodingRepository
from app.modules.face_encoding.Dtos.FaceEncodingRequestDto import FaceEncodingCreateRequestDto, FaceEncodingCreateFromImageRequestDto, FaceEncodingUpdateRequestDto, FaceGuidanceRequestDto, FaceGuidanceResponseDto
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
        # Enforce strict 5 unique poses per user
        existing = self._repo.get_by_user(db, payload.user_id)
        if len(existing) >= 5:
            raise BadRequestException("Maximum 5 face encodings per user reached. Please delete an existing one to add a new pose.")
        pose_label = getattr(payload, "pose_label", None)
        if pose_label:
            pose_label = pose_label.strip().lower()
            if any((getattr(e, "pose_label", None) or "").lower() == pose_label for e in existing):
                raise BadRequestException(f"Pose '{pose_label}' already enrolled for this user")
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

    def guidance(self, db: Session, payload) -> dict:
        # Stateless pose guidance - no DB write, uses analyzer.estimate_pose if available
        analyzer = FaceAnalyzer.get_instance()
        if hasattr(analyzer, "estimate_pose"):
            return analyzer.estimate_pose(payload.image_base64, getattr(payload, "expected_pose", None))
        # Fallback to extract with pose estimation
        result = analyzer.extract(payload.image_base64)
        if result is None:
            return {"pose_label": "none", "guidance": "No face detected — please center your face in the oval", "yaw": 0, "pitch": 0, "roll": 0, "det_score": 0, "box": None, "quality_pass": False}
        # If analyzer has no estimate_pose, derive from result
        pose = result.get("pose_label", "front") if "pose_label" in result else "front"
        return {"pose_label": pose, "guidance": "Hold steady", "yaw": 0, "pitch": 0, "roll": 0, "det_score": result.get("det_score", 0), "box": result.get("box"), "quality_pass": True}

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
