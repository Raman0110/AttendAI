from typing import Any, Generic, List, Optional, Protocol, Type, TypeVar
from uuid import UUID

from sqlalchemy import func
from sqlalchemy.orm import Session


class RepositoryModel(Protocol):
    id: Any
    is_deleted: Any


T = TypeVar("T", bound=RepositoryModel)


class BaseRepository(Generic[T]):
    """Generic repository with basic CRUD."""

    def __init__(self, model: Type[T]):
        self._model = model

    def get_by_id(self, db: Session, id: UUID) -> Optional[T]:  # UUID instead of int
        return (
            db.query(self._model)
            .filter(self._model.id == id, self._model.is_deleted == False)
            .first()
        )

    def get_all(self, db: Session, skip: int = 0, limit: int = 100) -> List[T]:
        return (
            db.query(self._model)
            .filter(self._model.is_deleted == False)
            .offset(skip)
            .limit(limit)
            .all()
        )

    def add(self, db: Session, entity: T) -> T:
        db.add(entity)
        db.flush()
        return entity

    def update(self, db: Session, entity: T) -> T:
        db.flush()
        return entity

    def soft_delete(self, db: Session, entity: T) -> T:
        entity.is_deleted = True
        db.flush()
        return entity

    def hard_delete(self, db: Session, entity: T) -> None:
        db.delete(entity)
        db.flush()

    def exists(self, db: Session, **filters) -> bool:
        query = db.query(self._model).filter(self._model.is_deleted == False)
        for key, value in filters.items():
            query = query.filter(getattr(self._model, key) == value)
        return query.first() is not None

    def count(self, db: Session, **filters) -> int:
        query = db.query(func.count(self._model.id)).filter(self._model.is_deleted == False)
        for key, value in filters.items():
            query = query.filter(getattr(self._model, key) == value)
        return query.scalar()
