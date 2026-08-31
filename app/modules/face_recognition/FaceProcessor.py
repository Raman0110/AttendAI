from typing import Any, List, Tuple, cast
from uuid import UUID

import numpy as np
from sqlalchemy.orm import Session

from app.modules.face_recognition.Contracts.IFaceDetector import IFaceDetector
from app.modules.face_recognition.Contracts.IFaceMatcher import IFaceMatcher
from app.modules.face_recognition.FaceDetector import FaceDetector
from app.modules.face_recognition.FaceMatcher import FaceMatcher
from app.modules.face_recognition.Dtos.FaceRecognitionDto import DetectedFaceDto, MatchResultDto
from app.modules.face_encoding.FaceEncodingRepository import FaceEncodingRepository
from app.modules.auth.AuthRepository import AuthRepository


class FaceProcessor:
    """
    Orchestrator that coordinates face detection and matching.
    
    Flow:
      1. Accept an RGB image
      2. Use Algorithm 1 (FaceDetector) to detect all faces
      3. Extract 128-d encoding for each detected face
      4. Use Algorithm 2 (FaceMatcher) to match against enrolled encodings
      5. Look up student details for matched IDs
      6. Return results
    """

    def __init__(
        self,
        detector: IFaceDetector | None = None,
        matcher: IFaceMatcher | None = None,
    ):
        self._detector = detector or FaceDetector()
        self._matcher = matcher or FaceMatcher()
        self._encoding_repo = FaceEncodingRepository()
        self._user_repo = AuthRepository()

    def process_image(
        self, db: Session, image: np.ndarray, threshold: float = 0.5
    ) -> Tuple[List[MatchResultDto], List[DetectedFaceDto]]:
        """
        Process an image: detect faces and match against enrolled encodings.

        Args:
            db: Database session.
            image: RGB image as numpy array.
            threshold: Matching threshold.

        Returns:
            (matches, detected_faces) tuple.
        """
        face_locations = self._detector.detect_faces(image)

        if not face_locations:
            return [], []

        try:
            face_recognition = cast(Any, __import__("face_recognition"))
            face_encodings = face_recognition.face_encodings(image, face_locations)
        except ImportError:
            face_encodings = [np.zeros(128) for _ in face_locations]

        enrolled = self._load_enrolled_encodings(db)
        matches = []
        detected_faces = []

        for i, (face_loc, face_encoding) in enumerate(zip(face_locations, face_encodings)):
            top, right, bottom, left = face_loc
            detected_faces.append(
                DetectedFaceDto(
                    bounding_box=[top, right, bottom, left],
                    encoding=face_encoding.tolist() if face_encoding is not None else None,
                )
            )

            if face_encoding is not None and enrolled:
                result = self._matcher.find_nearest_match(face_encoding, enrolled, threshold)
                if result:
                    student_id, confidence = result
                    student = self._user_repo.get_by_id(db, UUID(student_id))
                    match_result = MatchResultDto(
                        student_id=UUID(student_id),
                        student_name=student.full_name if student else None,
                        confidence=round(confidence, 4),
                        is_known=True,
                    )
                else:
                    match_result = MatchResultDto(is_known=False)
            else:
                match_result = MatchResultDto(is_known=False)

            matches.append(match_result)

        return matches, detected_faces

    def _load_enrolled_encodings(self, db: Session) -> List[Tuple[str, np.ndarray]]:
        """
        Load all enrolled face encodings from the database.

        Returns:
            List of (student_id, encoding) tuples.
        """
        from app.modules.face_encoding.FaceEncoding import FaceEncoding

        encodings = (
            db.query(FaceEncoding)
            .filter(FaceEncoding.is_deleted == False)
            .all()
        )
        return [(str(e.user_id), np.array(e.encoding, dtype=np.float64)) for e in encodings if e.encoding is not None]
