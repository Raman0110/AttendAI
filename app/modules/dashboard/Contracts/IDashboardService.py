from abc import ABC, abstractmethod
from datetime import date
from typing import Dict, Any

from sqlalchemy.orm import Session


class IDashboardService(ABC):

    @abstractmethod
    def get_summary(self, db: Session) -> Dict[str, Any]:
        pass
