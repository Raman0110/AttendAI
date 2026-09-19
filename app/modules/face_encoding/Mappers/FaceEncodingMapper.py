from app.modules.face_encoding.FaceEncoding import FaceEncoding
from app.modules.face_encoding.Dtos.FaceEncodingRequestDto import FaceEncodingCreateRequestDto, FaceEncodingCreateFromImageRequestDto, FaceEncodingUpdateRequestDto
from app.modules.face_encoding.Dtos.FaceEncodingResponseDto import FaceEncodingResponseDto


class FaceEncodingMapper:

    @staticmethod
    def to_entity(dto: FaceEncodingCreateRequestDto) -> FaceEncoding:
        return FaceEncoding(
            user_id=dto.user_id,
            encoding=dto.encoding,
            image_count=dto.image_count or 1,
        )

    @staticmethod
    def to_entity_from_image(dto: FaceEncodingCreateFromImageRequestDto, embedding: list[float], box: list[float], score: float) -> FaceEncoding:
        return FaceEncoding(
            user_id=dto.user_id,
            embedding_512=embedding,
            detection_box=box,
            detection_score=score,
            image_count=dto.image_count or 1,
            pose_label=getattr(dto, "pose_label", None),
        )

    @staticmethod
    def to_updated_entity(entity: FaceEncoding, dto: FaceEncodingUpdateRequestDto) -> FaceEncoding:
        if dto.encoding is not None:
            entity.encoding = dto.encoding
        if dto.image_count is not None:
            entity.image_count = dto.image_count
        return entity

    @staticmethod
    def to_response(entity: FaceEncoding) -> FaceEncodingResponseDto:
        return FaceEncodingResponseDto(
            id=entity.id,
            user_id=entity.user_id,
            user_name=entity.user.full_name if entity.user else None,
            encoding=entity.encoding,
            embedding_512=entity.embedding_512,
            detection_box=entity.detection_box,
            detection_score=entity.detection_score,
            image_count=entity.image_count,
            pose_label=getattr(entity, "pose_label", None),
            created_at=entity.created_at,
            updated_at=entity.updated_at,
        )
