from abc import ABC, abstractmethod
from sqlalchemy.orm import Session


class IUnitOfWork(ABC):
    """Unit of Work interface."""
    
    @abstractmethod
    def commit(self):
        pass
    
    @abstractmethod
    def rollback(self):
        pass
    
    @abstractmethod
    def flush(self):
        pass


class UnitOfWork(IUnitOfWork):
    """Unit of Work implementation (manages transactions)."""
    
    def __init__(self, db: Session):
        self._db = db
    
    def commit(self):
        """Save changes (like SaveChangesAsync)."""
        self._db.commit()
    
    def rollback(self):
        """Rollback transaction."""
        self._db.rollback()
    
    def flush(self):
        """Flush pending changes."""
        self._db.flush()
    
    def __enter__(self):
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        if exc_type is not None:
            self.rollback()
        # Session is managed externally, don't close here