from sqlalchemy.orm import Session
from app.core.base_repository import BaseRepository
from app.models.semester import Semester


class SemesterRepository(BaseRepository[Semester]):
    """Repository for Semester LOV"""

    def __init__(self, db: Session):
        super().__init__(Semester)
        self.db = db
        self.model = Semester  # Alias for _model

    def get_by_code(self, code: str):
        """Get semester by code"""
        return self.db.query(self._model).filter(self._model.code == code, self._model.is_deleted == False).first()

    def get_active_semesters(self):
        """Get all active semesters"""
        return self.db.query(self._model).filter(self._model.is_active == True, self._model.is_deleted == False).all()
    
    def create(self, **kwargs):
        """Create a new semester"""
        semester = self._model(**kwargs)
        return self.add(self.db, semester)
    
    def get_by_id(self, id):
        """Get semester by ID"""
        return super().get_by_id(self.db, id)
    
    def get_all(self, skip: int = 0, limit: int = 100):
        """Get all semesters"""
        return super().get_all(self.db, skip, limit)
    
    def update(self, id, **kwargs):
        """Update a semester"""
        semester = self.get_by_id(id)
        if semester:
            for key, value in kwargs.items():
                if value is not None:
                    setattr(semester, key, value)
            return super().update(self.db, semester)
        return None
    
    def delete(self, id):
        """Delete a semester"""
        semester = self.get_by_id(id)
        if semester:
            return self.soft_delete(self.db, semester)
        return None
