from typing import Optional, List
from uuid import UUID
from sqlalchemy.orm import Session
from app.core.base_repository import BaseRepository
from app.models.face_encoding import FaceEncoding

class FaceEncodingRepository(BaseRepository[FaceEncoding]):
    def __init__(self):
        super().__init__(FaceEncoding)

    def get_by_student(self, db: Session, student_id: UUID) -> List[FaceEncoding]:
        return (
            db.query(FaceEncoding)
            .filter(
                FaceEncoding.student_id == student_id,
                FaceEncoding.is_deleted == False
            )
            .all()
        )

    def get_by_student_and_encoding(self, db: Session, student_id: UUID) -> Optional[FaceEncoding]:
        return (
            db.query(FaceEncoding)
            .filter(
                FaceEncoding.student_id == student_id,
                FaceEncoding.is_deleted == False
            )
            .first()
        )