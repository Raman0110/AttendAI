from typing import Generic, List, Optional, Type, TypeVar

from sqlalchemy.orm import Session

from app.core.base_entity import BaseEntity

T = TypeVar("T", bound=BaseEntity)


class BaseRepository(Generic[T]):
    """Generic repository with basic CRUD."""
    
    def __init__(self, model: Type[T]):
        self._model = model
    
    def get_by_id(self, db: Session, id: int) -> Optional[T]:
        return db.query(self._model).filter(self._model.id == id).first()
    
    def get_all(self, db: Session, skip: int = 0, limit: int = 100) -> List[T]:
        return db.query(self._model).offset(skip).limit(limit).all()
    
    def add(self, db: Session, entity: T) -> T:
        db.add(entity)
        db.flush()
        return entity
    
    def update(self, db: Session, entity: T) -> T:
        db.flush()
        return entity
    
    def delete(self, db: Session, entity: T) -> None:
        db.delete(entity)
        db.flush()
    
    def exists(self, db: Session, **filters) -> bool:
        query = db.query(self._model)
        for key, value in filters.items():
            query = query.filter(getattr(self._model, key) == value)
        return query.first() is not None
    
    def count(self, db: Session, **filters) -> int:
        from sqlalchemy import func
        query = db.query(func.count(self._model.id))
        for key, value in filters.items():
            query = query.filter(getattr(self._model, key) == value)
        return query.scalar()
