import logging
import re
from typing import List, Optional, Protocol, Tuple, cast
from uuid import UUID

from sqlalchemy.orm import Session

from app.core.exceptions import NotFoundException, BadRequestException
from app.core.unit_of_work import UnitOfWork
from app.modules.email_setting.EmailSettingService import EmailSettingService
from app.modules.email_template.Contracts.IEmailTemplateRepository import IEmailTemplateRepository
from app.modules.email_template.Contracts.IEmailTemplateService import IEmailTemplateService
from app.modules.email_template.Dtos.EmailTemplateRequestDto import (
    EmailTemplateCreateRequestDto,
    EmailTemplateUpdateRequestDto,
    RecipientScopeDto,
    SendEmailRequestDto,
    SendNoticeRequestDto,
)
from app.modules.email_template.Dtos.EmailTemplateResponseDto import (
    EmailTemplateResponseDto,
    SendEmailResultDto,
)
from app.modules.email_template.EmailTemplate import EmailTemplate
from app.modules.email_template.EmailTemplateRepository import EmailTemplateRepository
from app.modules.email_template.Mappers.EmailTemplateMapper import EmailTemplateMapper
from app.modules.auth.AuthRepository import AuthRepository
from app.modules.auth.User import User

logger = logging.getLogger(__name__)

_TOKEN_RE = re.compile(r"\{([a-zA-Z_][a-zA-Z0-9_]*)\}")


class RecipientPayload(Protocol):
    recipients: RecipientScopeDto


def render_template(template: str, context: dict) -> str:
    def _sub(match: re.Match) -> str:
        key = match.group(1)
        value = context.get(key)
        return str(value) if value is not None else match.group(0)

    return _TOKEN_RE.sub(_sub, template)


class EmailTemplateService(IEmailTemplateService):

    def __init__(self):
        self._repo: IEmailTemplateRepository = EmailTemplateRepository()
        self._auth_repo = AuthRepository()

    def get_all(self, db: Session, template_type: Optional[str] = None) -> List[EmailTemplateResponseDto]:
        templates = self._repo.get_all(db, template_type=template_type)
        return [EmailTemplateMapper.to_response(t) for t in templates]

    def get_by_id(self, db: Session, template_id: UUID) -> EmailTemplateResponseDto:
        template = self._repo.get_by_id(db, template_id)
        if template is None:
            raise NotFoundException(f"Email template with id {template_id} not found")
        return EmailTemplateMapper.to_response(template)

    def create(self, db: Session, payload: EmailTemplateCreateRequestDto) -> EmailTemplateResponseDto:
        template = EmailTemplateMapper.to_entity(payload)
        with UnitOfWork(db) as uow:
            self._repo.add(db, template)
            uow.commit()
        return EmailTemplateMapper.to_response(template)

    def update(self, db: Session, template_id: UUID, payload: EmailTemplateUpdateRequestDto) -> EmailTemplateResponseDto:
        template = self._repo.get_by_id(db, template_id)
        if template is None:
            raise NotFoundException(f"Email template with id {template_id} not found")
        template = EmailTemplateMapper.apply(template, payload)
        with UnitOfWork(db) as uow:
            self._repo.update(db, template)
            uow.commit()
        return EmailTemplateMapper.to_response(template)

    def delete(self, db: Session, template_id: UUID) -> None:
        template = self._repo.get_by_id(db, template_id)
        if template is None:
            raise NotFoundException(f"Email template with id {template_id} not found")
        with UnitOfWork(db) as uow:
            self._repo.soft_delete(db, template)
            uow.commit()

    def send_typed(
        self, db: Session, template_type: str, to_email: str,
        context: dict, fallback_subject: str, fallback_body: str,
    ) -> None:
        subject, body = self.render_typed(db, template_type, context, fallback_subject, fallback_body)
        EmailSettingService().send(db, to_email, subject, body)

    def render_typed(
        self, db: Session, template_type: str,
        context: dict, fallback_subject: str, fallback_body: str,
    ) -> Tuple[str, str]:
        """Render (subject, body) without sending — used by the async email queue."""
        template = self._repo.get_active_by_type(db, template_type)
        if template is not None:
            subject = render_template(template.subject, context)
            body = render_template(template.body, context)
        else:
            subject = render_template(fallback_subject, context)
            body = render_template(fallback_body, context)
        return subject, body

    def build_user_context(self, db: Session, user: User) -> dict:
        """Per-recipient template context (shared by sync send and async publish)."""
        from app.modules.program.ProgramRepository import ProgramRepository
        from app.modules.semester.SemesterRepository import SemesterRepository
        return {
            "full_name": cast(Optional[str], user.full_name) or cast(str, user.username),
            "username": user.username,
            "email": user.email,
            "program_name": (lambda p: cast(Optional[str], p.name) if p is not None else None)(
                ProgramRepository().get_by_id(db, cast(UUID, user.program_id)) if user.program_id else None
            ),
            "semester_name": (lambda s: cast(Optional[str], s.name) if s is not None else None)(
                SemesterRepository().get_by_id(db, cast(UUID, user.semester_id)) if user.semester_id else None
            ),
            "institution": "AttendAI",
        }

    def send(self, db: Session, payload: SendEmailRequestDto) -> SendEmailResultDto:
        template = self._repo.get_by_id(db, payload.template_id)
        if template is None:
            raise NotFoundException(f"Email template with id {payload.template_id} not found")

        recipients, skipped = self._resolve_recipients(db, payload)
        if not recipients:
            raise BadRequestException("No recipients matched the selected scope")

        result = self._send_all(db, recipients, template.subject, template.body)
        result.skipped = skipped
        return result

    def send_notice(self, db: Session, payload: SendNoticeRequestDto) -> SendEmailResultDto:
        # Resolve email-eligible recipients (active students with email) for SMTP
        recipients, skipped = self._resolve_recipients(db, payload)
        # Also resolve in-app recipients (all active students, email not required) for Bell — ensures Bell even if email missing/invalid
        inapp_recipients, _ = self._resolve_recipients_for_inapp(db, payload)
        if not recipients and not inapp_recipients:
            raise BadRequestException("No recipients matched the selected scope")
        # In-app notification first — never blocked by SMTP
        try:
            from app.modules.notification.NotificationService import NotificationService
            if inapp_recipients:
                user_ids = [u.id for u in inapp_recipients]
                body_preview = (payload.body[:180] + "...") if len(payload.body) > 180 else payload.body
                NotificationService().create_bulk(db, user_ids, payload.subject[:200], body_preview, "notice", "/dashboard")
        except Exception as ex:
            logger.warning(f"[send_notice] in-app notification failed: {ex}")
        if not recipients:
            # No email-eligible, but Bell already sent — return success with skipped note
            result = SendEmailResultDto(recipients=len(inapp_recipients))
            result.sent = 0
            result.skipped = skipped + [f"{u.username}: no email — in-app only" for u in inapp_recipients if u not in recipients]
            return result
        # Pure async: render per-recipient content now (fast, local DB) and queue
        # delivery. The worker sends via SMTP; the response never waits for it.
        from app.modules.email_template.EmailTasks import publish_many_background
        messages = []
        for user in recipients:
            to_email = cast(Optional[str], user.email)
            if not to_email:
                continue
            context = self.build_user_context(db, user)
            subject_rendered = render_template(payload.subject, context)
            body_rendered = render_template(payload.body, context)
            messages.append((to_email, subject_rendered, body_rendered, "notice"))
        queued_via = publish_many_background(messages) if messages else "queued"
        logger.info(f"[send_notice] queued {len(messages)} email(s) via {queued_via}")
        result = SendEmailResultDto(
            recipients=len(recipients),
            sent=len(messages),
            failed=0,
            errors=[],
            skipped=(skipped or []),
        )
        return result

    def _send_all(self, db: Session, recipients: List[User], subject: str, body: str) -> SendEmailResultDto:
        # Use single SMTP connection for whole batch (≤20 students ~ 10s, not N*15s)
        import smtplib
        email_service = EmailSettingService()
        result = SendEmailResultDto(recipients=len(recipients))
        # Hard fail if SMTP not configured — caller expects throw "Email settings not configured"
        setting = email_service._ensure_singleton(db)
        email_service._assert_configured(setting)
        client = email_service._to_client(setting)
        # Quick regex for obviously invalid emails — fast skip without SMTP 10s wait (per “ignore bad address”)
        _email_re = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
        # Try single connection for batch
        server = None
        try:
            server = client._connect()
        except Exception as ex:
            # Config/auth/network failure → all failed, will throw friendly message via helpers
            for user in recipients:
                result.failed += 1
                result.errors.append(f"{user.username}: {ex}")
            return result
        try:
            for user in recipients:
                from app.modules.program.ProgramRepository import ProgramRepository
                from app.modules.semester.SemesterRepository import SemesterRepository
                context = {
                    "full_name": cast(Optional[str], user.full_name) or cast(str, user.username),
                    "username": user.username,
                    "email": user.email,
                    "program_name": (lambda p: cast(Optional[str], p.name) if p is not None else None)(
                        ProgramRepository().get_by_id(db, cast(UUID, user.program_id)) if user.program_id else None
                    ),
                    "semester_name": (lambda s: cast(Optional[str], s.name) if s is not None else None)(
                        SemesterRepository().get_by_id(db, cast(UUID, user.semester_id)) if user.semester_id else None
                    ),
                    "institution": "AttendAI",
                }
                subject_rendered = render_template(subject, context)
                body_rendered = render_template(body, context)
                to_email = cast(Optional[str], user.email)
                if not to_email or not _email_re.match(to_email):
                    # Per your “ignore bad address” → count as sent + skipped note, not failed, so toast stays green
                    result.sent += 1
                    result.skipped = getattr(result, 'skipped', []) or []
                    # Ensure skipped list exists
                    if not hasattr(result, 'skipped') or result.skipped is None:
                        result.skipped = []
                    result.skipped.append(f"{user.username}: invalid email ignored")
                    continue
                # Build message once per user
                from email.message import EmailMessage
                msg = EmailMessage()
                msg["From"] = f"{client._config.sender_name} <{client._config.sender_email}>"
                msg["To"] = to_email
                msg["Subject"] = subject_rendered
                msg.set_content(body_rendered or "")
                try:
                    server.send_message(msg)
                    result.sent += 1
                except smtplib.SMTPRecipientsRefused as ex:
                    # 550 address not found → treat as ignored per “wait until sent, ignore bad address” → success green, audit in skipped
                    logger.warning(f"[send_all] recipient refused {to_email}: {ex}")
                    result.sent += 1
                    if not hasattr(result, 'skipped') or result.skipped is None:
                        result.skipped = []
                    result.skipped.append(f"{user.username}: invalid address ignored")
                except smtplib.SMTPSenderRefused as ex:
                    # Sender refused is config error — hard fail this recipient
                    result.failed += 1
                    result.errors.append(f"{user.username}: sender refused — {ex}")
                except Exception as ex:
                    # Auth/disconnect/timeout → real failure
                    result.failed += 1
                    # Use friendly message from email_client
                    try:
                        from app.core.email_client import _friendly_smtp_message as _fsm
                        msg_f = _fsm(ex)
                    except Exception:
                        msg_f = str(ex)
                    result.errors.append(f"{user.username}: {msg_f}")
        finally:
            try:
                if server:
                    server.quit()
            except Exception:
                pass
        # Ensure skipped is list
        if not hasattr(result, 'skipped') or result.skipped is None:
            result.skipped = []
        return result

    def _resolve_recipients(self, db: Session, payload: RecipientPayload) -> Tuple[List[User], List[str]]:
        scope = payload.recipients.scope
        if scope == "custom":
            ids = payload.recipients.user_ids or []
            users = self._auth_repo.get_users_by_ids(db, ids)
            skipped = [
                str(uid) for uid in ids
                if not any(u.id == uid for u in users)
            ]
            resolved, dropped = self._partition_eligible(users)
            skipped.extend(dropped)
            return resolved, [f"{item}: not an eligible active student" for item in skipped]
        if scope == "program":
            if payload.recipients.program_id is None:
                raise BadRequestException("Program scope requires program_id")
            users = self._auth_repo.get_by_program(db, payload.recipients.program_id)
            return self._partition_eligible(users)
        if scope == "semester":
            if payload.recipients.program_id is None or payload.recipients.semester_id is None:
                raise BadRequestException("Semester scope requires program_id and semester_id")
            users = self._auth_repo.get_by_program_semester(
                db, payload.recipients.program_id, payload.recipients.semester_id
            )
            return self._partition_eligible(users)
        if scope == "classes":
            targets = payload.recipients.class_ids or []
            if not targets:
                raise BadRequestException("Classes scope requires class_ids")
            seen = set()
            result: List[User] = []
            dropped: List[str] = []
            for target in targets:
                for user in self._auth_repo.get_by_program_semester(db, target.program_id, target.semester_id):
                    if user.id not in seen:
                        seen.add(user.id)
                        result.append(user)
            resolved, dropped_list = self._partition_eligible(result)
            return resolved, dropped_list
        users = self._auth_repo.get_active_users(db)
        return self._partition_eligible(users)

    def _partition_eligible(self, users: List[User]) -> Tuple[List[User], List[str]]:
        eligible: List[User] = []
        skipped: List[str] = []
        for user in users:
            role = getattr(user, "role", None)
            if role == "student" and user.is_active and user.email is not None:
                eligible.append(user)
            else:
                reason = "not an active student with an email"
                skipped.append(f"{user.username}: {reason}")
        return eligible, skipped

    def _resolve_recipients_for_inapp(self, db: Session, payload: RecipientPayload) -> Tuple[List[User], List[str]]:
        """For Bell: all active students regardless of email, so in-app works even if email missing/invalid."""
        scope = payload.recipients.scope
        if scope == "custom":
            ids = payload.recipients.user_ids or []
            users = self._auth_repo.get_users_by_ids(db, ids)
            skipped = [str(uid) for uid in ids if not any(u.id == uid for u in users)]
            eligible: List[User] = []
            dropped: List[str] = []
            for u in users:
                role = getattr(u, "role", None)
                if role == "student" and u.is_active:
                    eligible.append(u)
                else:
                    dropped.append(f"{u.username}: not an active student")
            skipped.extend(dropped)
            return eligible, skipped
        if scope == "program":
            if payload.recipients.program_id is None:
                raise BadRequestException("Program scope requires program_id")
            users = self._auth_repo.get_by_program(db, payload.recipients.program_id)
            eligible = [u for u in users if getattr(u, "role", None) == "student" and u.is_active]
            skipped = [f"{u.username}: not an active student" for u in users if not (getattr(u, "role", None) == "student" and u.is_active)]
            return eligible, skipped
        if scope == "semester":
            if payload.recipients.program_id is None or payload.recipients.semester_id is None:
                raise BadRequestException("Semester scope requires program_id and semester_id")
            users = self._auth_repo.get_by_program_semester(db, payload.recipients.program_id, payload.recipients.semester_id)
            eligible = [u for u in users if getattr(u, "role", None) == "student" and u.is_active]
            skipped = [f"{u.username}: not an active student" for u in users if not (getattr(u, "role", None) == "student" and u.is_active)]
            return eligible, skipped
        if scope == "classes":
            targets = payload.recipients.class_ids or []
            if not targets:
                raise BadRequestException("Classes scope requires class_ids")
            seen = set()
            result: List[User] = []
            for target in targets:
                for user in self._auth_repo.get_by_program_semester(db, target.program_id, target.semester_id):
                    if user.id not in seen:
                        seen.add(user.id)
                        result.append(user)
            eligible = [u for u in result if getattr(u, "role", None) == "student" and u.is_active]
            skipped = [f"{u.username}: not an active student" for u in result if not (getattr(u, "role", None) == "student" and u.is_active)]
            return eligible, skipped
        users = self._auth_repo.get_active_users(db)
        eligible = [u for u in users if getattr(u, "role", None) == "student" and u.is_active]
        skipped = [f"{u.username}: not an active student" for u in users if not (getattr(u, "role", None) == "student" and u.is_active)]
        return eligible, skipped

    @staticmethod
    def _is_student(user: User) -> bool:
        role = getattr(user, "role", None)
        return role == "student" and user.is_active and user.email is not None
