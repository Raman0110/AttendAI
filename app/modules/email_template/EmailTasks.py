import logging
import threading
from typing import List, Tuple

logger = logging.getLogger(__name__)


def send_email_background(to_email: str, subject: str, body_text: str, kind: str = "generic") -> str:
    """Enqueue one email for async delivery. NEVER raises and NEVER blocks on SMTP.

    Returns "queued" when RabbitMQ accepted it, else "background-direct" (a daemon
    thread sends it directly so the HTTP response is still instant).
    """
    from app.core.mq import publish_email_messages

    message = {"to_email": to_email, "subject": subject, "body_text": body_text or "", "kind": kind}
    try:
        publish_email_messages([message])
        return "queued"
    except Exception as ex:
        logger.warning(f"[email-tasks] broker unreachable, falling back to background direct send: {ex}")
        thread = threading.Thread(
            target=_direct_send_fallback,
            args=(to_email, subject, body_text or ""),
            daemon=False,
        )
        thread.start()
        return "background-direct"


def publish_many_background(messages: List[Tuple[str, str, str, str]]) -> str:
    """Enqueue many (to, subject, body, kind) emails. Same never-block guarantee."""
    from app.core.mq import publish_email_messages

    payloads = [
        {"to_email": to_email, "subject": subject, "body_text": body or "", "kind": kind}
        for to_email, subject, body, kind in messages
    ]
    if not payloads:
        return "queued"
    try:
        publish_email_messages(payloads)
        return "queued"
    except Exception as ex:
        logger.warning(f"[email-tasks] broker unreachable for {len(payloads)} email(s), background direct fallback: {ex}")
        thread = threading.Thread(
            target=_direct_send_many_fallback,
            args=(payloads,),
            daemon=False,
        )
        thread.start()
        return "background-direct"


def _direct_send_fallback(to_email: str, subject: str, body_text: str) -> None:
    _direct_send_many_fallback([{"to_email": to_email, "subject": subject, "body_text": body_text}])


def _direct_send_many_fallback(payloads: list) -> None:
    # Last-resort path when the broker is down: send directly with a FRESH db
    # session (the request session is already closed). Runs in a daemon thread.
    from app.core.database import SessionLocal
    from app.modules.email_setting.EmailSettingService import EmailSettingService

    db = SessionLocal()
    try:
        service = EmailSettingService()
        for item in payloads:
            try:
                service.send(db, item["to_email"], item["subject"], item.get("body_text", ""))
                logger.info(f"[email-tasks] fallback direct email sent to {item['to_email']}")
            except Exception as ex:
                logger.error(f"[email-tasks] fallback direct email failed for {item.get('to_email')}: {ex}")
    finally:
        try:
            db.close()
        except Exception:
            pass
