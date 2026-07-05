from app.modules.face_encoding.Dtos.FaceEncodingRequestDto import FaceEncodingCreateRequestDto, FaceEncodingUpdateRequestDto


class FaceEncodingRequestDtoValidator:

    @staticmethod
    def validate_create(dto: FaceEncodingCreateRequestDto) -> list[str]:
        errors = []
        if not dto.encoding:
            errors.append("Encoding is required")
        elif len(dto.encoding) != 128:
            errors.append("Encoding must be exactly 128 dimensions")
        return errors

    @staticmethod
    def validate_update(dto: FaceEncodingUpdateRequestDto) -> list[str]:
        errors = []
        if dto.encoding is not None and len(dto.encoding) != 128:
            errors.append("Encoding must be exactly 128 dimensions")
        return errors
