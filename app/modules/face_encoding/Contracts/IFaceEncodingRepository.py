from abc import ABC, abstractmethod
from typing import Optional, List
from uuid import UUID

from sqlalchemy.orm import Session

from app.modules.face_encoding.FaceEncoding import FaceEncoding


class IFaceEncodingRepository(ABC):

    @abstractmethod
    def get_by_id(self, db: Session, id: UUID) -> Optional[FaceEncoding]:
        pass

    @abstractmethod
    def get_all(self, db: Session, skip: int = 0, limit: int = 100) -> List[FaceEncoding]:
        pass

    @abstractmethod
    def add(self, db: Session, entity: FaceEncoding) -> FaceEncoding:
        pass

    @abstractmethod
    def update(self, db: Session, entity: FaceEncoding) -> FaceEncoding:
        pass

    @abstractmethod
    def soft_delete(self, db: Session, entity: FaceEncoding) -> FaceEncoding:
        pass

    @abstractmethod
    def get_by_user(self, db: Session, user_id: UUID) -> List[FaceEncoding]:
        pass

    @abstractmethod
    def get_by_user_primary(self, db: Session, user_id: UUID) -> Optional[FaceEncoding]:
        pass
