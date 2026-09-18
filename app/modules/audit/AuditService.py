import logging
import json
import re
from typing import Optional, Any, Dict
from uuid import UUID

from sqlalchemy.orm import Session

from app.core.database import SessionLocal
from app.modules.audit.AuditLog import AuditLog
from app.modules.audit.AuditLogRepository import AuditLogRepository

logger = logging.getLogger(__name__)

REDACTED_FIELDS = {"password_hash", "password_salt", "password", "encoding", "embedding_512", "embedding", "detection_box", "face_encoding"}
MASK_FIELDS = {"email", "parent_email", "phone_number", "parent_number"}

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")

def _mask_email(v: str) -> str:
    try:
        if not isinstance(v, str) or "@" not in v:
            return "[REDACTED]"
        local, domain = v.split("@", 1)
        if len(local) <= 2:
            return f"{local[0]}***@{domain}"
        return f"{local[0]}***{local[-1]}@{domain}"
    except Exception:
        return "[REDACTED]"

def _mask_phone(v: str) -> str:
    try:
        s = str(v)
        if len(s) <= 4:
            return "****"
        return s[:3] + "****" + s[-2:]
    except Exception:
        return "[REDACTED]"

def _sanitize(obj: Any) -> Any:
    if isinstance(obj, dict):
        out = {}
        for k, v in obj.items():
            lk = str(k).lower()
            if lk in REDACTED_FIELDS or "password" in lk:
                out[k] = "[REDACTED]"
            elif lk in MASK_FIELDS:
                if isinstance(v, str) and "@" in v:
                    out[k] = _mask_email(v)
                elif isinstance(v, str) and v:
                    out[k] = _mask_phone(v)
                else:
                    out[k] = "[REDACTED]" if v else v
            elif isinstance(v, (dict, list)):
                out[k] = _sanitize(v)
            else:
                # Truncate long text (e.g., leave reason)
                if isinstance(v, str) and len(v) > 300:
                    out[k] = v[:300] + "..."
                else:
                    out[k] = v
        return out
    elif isinstance(obj, list):
        return [_sanitize(x) for x in obj]
    return obj

class AuditService:
    def __init__(self):
        self._repo = AuditLogRepository()

    def _log_sync(self, actor_id: Optional[UUID], actor_name: Optional[str], action: str, entity_type: str, entity_id: Optional[UUID], before: Optional[Dict[str, Any]], after: Optional[Dict[str, Any]], ip: Optional[str], user_agent: Optional[str]):
        # This runs in background thread / BackgroundTasks, own DB session
        db = SessionLocal()
        try:
            # Sanitize before save
            b = _sanitize(before) if before else None
            a = _sanitize(after) if after else None
            entity = AuditLog(
                actor_id=actor_id,
                actor_name=actor_name,
                action=action,
                entity_type=entity_type,
                entity_id=entity_id,
                before=b,
                after=a,
                ip=ip,
                user_agent=user_agent[:300] if user_agent else None,
            )
            db.add(entity)
            db.commit()
            logger.info(f"[audit] {action} {entity_type}:{entity_id} by {actor_name or actor_id}")
        except Exception as ex:
            try:
                db.rollback()
            except Exception:
                pass
            logger.error(f"[audit] failed to log {action} {entity_type}: {ex}", exc_info=True)
        finally:
            try:
                db.close()
            except Exception:
                pass

    def log_async(self, actor_id: Optional[UUID], actor_name: Optional[str], action: str, entity_type: str, entity_id: Optional[UUID], before: Optional[Dict[str, Any]], after: Optional[Dict[str, Any]], ip: Optional[str], user_agent: Optional[str]):
        # Fire-and-forget via BackgroundTasks wrapper will call this; we just delegate to sync version with error isolation
        try:
            self._log_sync(actor_id, actor_name, action, entity_type, entity_id, before, after, ip, user_agent)
        except Exception as ex:
            logger.error(f"[audit] async wrapper failed: {ex}", exc_info=True)

    # Helper to extract actor name
    @staticmethod
    def actor_name_from_user(user) -> Optional[str]:
        if not user:
            return None
        return getattr(user, "full_name", None) or getattr(user, "username", None) or str(getattr(user, "id", ""))[:8]
