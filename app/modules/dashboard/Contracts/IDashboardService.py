from abc import ABC, abstractmethod
from datetime import date
from typing import Any, Dict, List, Optional
from uuid import UUID

from sqlalchemy.orm import Session


class IDashboardService(ABC):

    @abstractmethod
    def get_summary(self, db: Session, program_id: Optional[UUID] = None, semester_id: Optional[UUID] = None, subject_id: Optional[UUID] = None, start_date: Optional[date] = None, end_date: Optional[date] = None) -> Dict[str, Any]:
        pass

    @abstractmethod
    def get_teacher_summary(self, db: Session, teacher_id: UUID, program_id: Optional[UUID] = None, semester_id: Optional[UUID] = None, subject_id: Optional[UUID] = None, start_date: Optional[date] = None, end_date: Optional[date] = None) -> Dict[str, Any]:
        pass

    @abstractmethod
    def get_student_summary(self, db: Session, student_id: UUID, start_date: Optional[date] = None, end_date: Optional[date] = None) -> Dict[str, Any]:
        pass

    @abstractmethod
    def get_trends(self, db: Session, program_id: Optional[UUID] = None, semester_id: Optional[UUID] = None, subject_id: Optional[UUID] = None, start_date: Optional[date] = None, end_date: Optional[date] = None, teacher_id: Optional[UUID] = None) -> List[Dict[str, Any]]:
        pass

    @abstractmethod
    def get_subject_breakdown(self, db: Session, program_id: Optional[UUID] = None, semester_id: Optional[UUID] = None, start_date: Optional[date] = None, end_date: Optional[date] = None, teacher_id: Optional[UUID] = None) -> List[Dict[str, Any]]:
        pass

    @abstractmethod
    def get_student_ranking(self, db: Session, program_id: Optional[UUID] = None, semester_id: Optional[UUID] = None, subject_id: Optional[UUID] = None, start_date: Optional[date] = None, end_date: Optional[date] = None, teacher_id: Optional[UUID] = None, limit: int = 20) -> List[Dict[str, Any]]:
        pass

    @abstractmethod
    def get_admin_overview(self, db: Session) -> Dict[str, Any]:
        pass

    @abstractmethod
    def train_at_risk_model(self, db: Session, program_id: Optional[UUID] = None, semester_id: Optional[UUID] = None, subject_id: Optional[UUID] = None, start_date: Optional[date] = None, end_date: Optional[date] = None) -> Dict[str, Any]:
        pass

    @abstractmethod
    def predict_at_risk(self, db: Session, program_id: Optional[UUID] = None, semester_id: Optional[UUID] = None, subject_id: Optional[UUID] = None, start_date: Optional[date] = None, end_date: Optional[date] = None, teacher_id: Optional[UUID] = None) -> List[Dict[str, Any]]:
        pass
