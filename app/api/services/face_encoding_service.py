from uuid import UUID
from typing import List
from sqlalchemy.orm import Session
from app.api.repositories.face_encoding_repository import FaceEncodingRepository
from app.core.exceptions import NotFoundException
from app.core.unit_of_work import UnitOfWork
from app.models.face_encoding import FaceEncoding
from app.shared.schemas.face_encoding_schema import FaceEncodingCreate, FaceEncodingUpdate

class FaceEncodingService:
    def __init__(self):
        self._repo = FaceEncodingRepository()

    def get_by_student(self, db: Session, student_id: UUID) -> List[FaceEncoding]:
        return self._repo.get_by_student(db, student_id)

    def get_by_id(self, db: Session, encoding_id: UUID) -> FaceEncoding:
        encoding = self._repo.get_by_id(db, encoding_id)
        if not encoding:
            raise NotFoundException(f"Face encoding with id {encoding_id} not found")
        return encoding

    def create(self, db: Session, payload: FaceEncodingCreate) -> FaceEncoding:
        encoding = FaceEncoding(
            student_id=payload.student_id,
            encoding=payload.encoding,
            image_count=payload.image_count or 1
        )
        
        with UnitOfWork(db) as uow:
            self._repo.add(db, encoding)
            uow.commit()
        
        return encoding

    def update(self, db: Session, encoding_id: UUID, payload: FaceEncodingUpdate) -> FaceEncoding:
        encoding = self.get_by_id(db, encoding_id)
        
        if payload.encoding is not None:
            encoding.encoding = payload.encoding
        if payload.image_count is not None:
            encoding.image_count = payload.image_count
        
        with UnitOfWork(db) as uow:
            self._repo.update(db, encoding)
            uow.commit()
        
        return encoding

    def delete(self, db: Session, encoding_id: UUID) -> None:
        encoding = self.get_by_id(db, encoding_id)
        with UnitOfWork(db) as uow:
            self._repo.soft_delete(db, encoding)
            uow.commit()