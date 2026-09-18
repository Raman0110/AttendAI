import logging
from typing import Optional, List
from uuid import UUID
from datetime import date

from fastapi import Depends, Query, Request
from fastapi.responses import StreamingResponse
import io
import csv

from sqlalchemy.orm import Session

from app.shared.api_router import ApiRouter
from app.core.database import get_db
from app.core.dependencies import require_role
from app.modules.auth.User import User
from app.shared.response_handler import ResponseHandler
from app.shared.api_response import ApiResponse
from app.modules.audit.Dtos.AuditLogResponseDto import AuditLogResponseDto
from app.modules.audit.AuditLogRepository import AuditLogRepository

logger = logging.getLogger(__name__)
router = ApiRouter(prefix="/api/audit-logs", tags=["Audit Logs"])
repo = AuditLogRepository()


@router.get("", response_model=ApiResponse[List[AuditLogResponseDto]])
def get_audit_logs(
    actor_id: Optional[UUID] = Query(None),
    action: Optional[str] = Query(None, description="CREATE|UPDATE|DELETE|LOGIN|SCAN|REVIEW|SEND_NOTICE"),
    entity_type: Optional[str] = Query(None),
    start_date: Optional[date] = Query(None),
    end_date: Optional[date] = Query(None),
    search: Optional[str] = Query(None),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(["admin"])),
):
    try:
        logs = repo.get_filtered(db, actor_id, action, entity_type, start_date, end_date, search, skip, limit)
        # Map to DTO
        data = []
        for l in logs:
            data.append(AuditLogResponseDto(
                id=l.id,
                actor_id=l.actor_id,
                actor_name=l.actor_name,
                action=l.action,
                entity_type=l.entity_type,
                entity_id=l.entity_id,
                before=l.before,
                after=l.after,
                ip=l.ip,
                user_agent=l.user_agent,
                created_at=l.created_at,
            ))
        return ResponseHandler.success(data=data, message="Audit logs retrieved")
    except Exception as ex:
        logger.error(f"[get_audit_logs] {ex}")
        return ResponseHandler.bad_request(message=str(ex))


@router.get("/export", response_model=None)
def export_audit_logs(
    actor_id: Optional[UUID] = Query(None),
    action: Optional[str] = Query(None),
    entity_type: Optional[str] = Query(None),
    start_date: Optional[date] = Query(None),
    end_date: Optional[date] = Query(None),
    search: Optional[str] = Query(None),
    limit: int = Query(500, ge=1, le=2000),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(["admin"])),
):
    try:
        logs = repo.get_filtered(db, actor_id, action, entity_type, start_date, end_date, search, 0, limit)
        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow(["id","timestamp","actor","action","entity_type","entity_id","before","after","ip"])
        for l in logs:
            import json
            writer.writerow([
                str(l.id),
                l.created_at.isoformat() if l.created_at else "",
                l.actor_name or str(l.actor_id or ""),
                l.action,
                l.entity_type,
                str(l.entity_id) if l.entity_id else "",
                json.dumps(l.before, ensure_ascii=False)[:1000] if l.before else "",
                json.dumps(l.after, ensure_ascii=False)[:1000] if l.after else "",
                l.ip or "",
            ])
        output.seek(0)
        headers = {"Content-Disposition": f"attachment; filename=AttendAI_Audit_{date.today().isoformat()}.csv"}
        return StreamingResponse(iter([output.getvalue()]), media_type="text/csv", headers=headers)
    except Exception as ex:
        logger.error(f"[export_audit] {ex}")
        return ResponseHandler.bad_request(message=str(ex))


@router.get("/{log_id}", response_model=ApiResponse[AuditLogResponseDto])
def get_by_id(
    log_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(["admin"])),
):
    try:
        l = repo.get_by_id(db, log_id)
        if not l:
            return ResponseHandler.bad_request(message="Audit log not found")
        dto = AuditLogResponseDto(
            id=l.id,
            actor_id=l.actor_id,
            actor_name=l.actor_name,
            action=l.action,
            entity_type=l.entity_type,
            entity_id=l.entity_id,
            before=l.before,
            after=l.after,
            ip=l.ip,
            user_agent=l.user_agent,
            created_at=l.created_at,
        )
        return ResponseHandler.success(data=dto, message="Audit log retrieved")
    except Exception as ex:
        logger.error(f"[get_by_id] {ex}")
        return ResponseHandler.bad_request(message=str(ex))
