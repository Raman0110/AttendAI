from sqlalchemy.orm import Session
from app.core.base_repository import BaseRepository
from app.models.program import Program


class ProgramRepository(BaseRepository[Program]):
    """Repository for Program LOV"""

    def __init__(self, db: Session):
        super().__init__(Program)
        self.db = db
        self.model = Program  # Alias for _model

    def get_by_code(self, code: str):
        """Get program by code"""
        return self.db.query(self._model).filter(self._model.code == code, self._model.is_deleted == False).first()

    def get_active_programs(self):
        """Get all active programs"""
        return self.db.query(self._model).filter(self._model.is_active == True, self._model.is_deleted == False).all()
    
    def create(self, **kwargs):
        """Create a new program"""
        program = self._model(**kwargs)
        return self.add(self.db, program)
    
    def get_by_id(self, id):
        """Get program by ID"""
        return super().get_by_id(self.db, id)
    
    def get_all(self, skip: int = 0, limit: int = 100):
        """Get all programs"""
        return super().get_all(self.db, skip, limit)
    
    def update(self, id, **kwargs):
        """Update a program"""
        program = self.get_by_id(id)
        if program:
            for key, value in kwargs.items():
                if value is not None:
                    setattr(program, key, value)
            return super().update(self.db, program)
        return None
    
    def delete(self, id):
        """Delete a program"""
        program = self.get_by_id(id)
        if program:
            return self.soft_delete(self.db, program)
        return None
