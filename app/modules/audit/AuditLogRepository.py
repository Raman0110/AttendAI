from typing import List, Optional
from uuid import UUID
from datetime import date

from sqlalchemy.orm import Session
from sqlalchemy import or_

from app.modules.audit.AuditLog import AuditLog


class AuditLogRepository:

    def add(self, db: Session, entity: AuditLog) -> AuditLog:
        db.add(entity)
        db.flush()
        return entity

    def get_by_id(self, db: Session, log_id: UUID) -> Optional[AuditLog]:
        return db.query(AuditLog).filter(AuditLog.id == log_id).first()

    def get_filtered(self, db: Session, actor_id: Optional[UUID] = None, action: Optional[str] = None, entity_type: Optional[str] = None, start_date: Optional[date] = None, end_date: Optional[date] = None, search: Optional[str] = None, skip: int = 0, limit: int = 50) -> List[AuditLog]:
        q = db.query(AuditLog)
        if actor_id:
            q = q.filter(AuditLog.actor_id == actor_id)
        if action:
            q = q.filter(AuditLog.action == action)
        if entity_type:
            q = q.filter(AuditLog.entity_type == entity_type)
        if start_date:
            q = q.filter(AuditLog.created_at >= start_date)
        if end_date:
            # inclusive end_date
            from datetime import datetime, time
            end_dt = datetime.combine(end_date, time.max)
            q = q.filter(AuditLog.created_at <= end_dt)
        if search:
            like = f"%{search}%"
            q = q.filter(or_(AuditLog.actor_name.ilike(like), AuditLog.entity_type.ilike(like), AuditLog.action.ilike(like)))
        q = q.order_by(AuditLog.created_at.desc()).offset(skip).limit(limit)
        return q.all()

    def count_filtered(self, db: Session, actor_id: Optional[UUID] = None, action: Optional[str] = None, entity_type: Optional[str] = None, start_date: Optional[date] = None, end_date: Optional[date] = None, search: Optional[str] = None) -> int:
        q = db.query(AuditLog)
        if actor_id:
            q = q.filter(AuditLog.actor_id == actor_id)
        if action:
            q = q.filter(AuditLog.action == action)
        if entity_type:
            q = q.filter(AuditLog.entity_type == entity_type)
        if start_date:
            q = q.filter(AuditLog.created_at >= start_date)
        if end_date:
            from datetime import datetime, time
            end_dt = datetime.combine(end_date, time.max)
            q = q.filter(AuditLog.created_at <= end_dt)
        if search:
            like = f"%{search}%"
            q = q.filter(or_(AuditLog.actor_name.ilike(like), AuditLog.entity_type.ilike(like), AuditLog.action.ilike(like)))
        return q.count()
