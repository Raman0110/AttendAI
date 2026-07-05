from typing import Optional, List
from uuid import UUID

from sqlalchemy.orm import Session, joinedload

from app.core.base_repository import BaseRepository
from app.modules.face_encoding.Contracts.IFaceEncodingRepository import IFaceEncodingRepository
from app.modules.face_encoding.FaceEncoding import FaceEncoding


class FaceEncodingRepository(BaseRepository[FaceEncoding], IFaceEncodingRepository):

    def __init__(self):
        super().__init__(FaceEncoding)

    def get_by_user(self, db: Session, user_id: UUID) -> List[FaceEncoding]:
        return (
            db.query(FaceEncoding)
            .options(joinedload(FaceEncoding.user))
            .filter(FaceEncoding.user_id == user_id, FaceEncoding.is_deleted == False)
            .all()
        )

    def get_by_user_primary(self, db: Session, user_id: UUID) -> Optional[FaceEncoding]:
        return (
            db.query(FaceEncoding)
            .filter(FaceEncoding.user_id == user_id, FaceEncoding.is_deleted == False)
            .first()
        )

    def get_all_active(self, db: Session) -> List[FaceEncoding]:
        return (
            db.query(FaceEncoding)
            .options(joinedload(FaceEncoding.user))
            .filter(FaceEncoding.is_deleted == False)
            .all()
        )

    def get_by_id(self, db: Session, id: UUID) -> Optional[FaceEncoding]:
        return super().get_by_id(db, id)

    def get_all(self, db: Session, skip: int = 0, limit: int = 100) -> List[FaceEncoding]:
        return super().get_all(db, skip=skip, limit=limit)

    def add(self, db: Session, entity: FaceEncoding) -> FaceEncoding:
        return super().add(db, entity)

    def update(self, db: Session, entity: FaceEncoding) -> FaceEncoding:
        return super().update(db, entity)

    def soft_delete(self, db: Session, entity: FaceEncoding) -> FaceEncoding:
        return super().soft_delete(db, entity)
