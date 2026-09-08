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
        template = self._repo.get_active_by_type(db, template_type)
        if template is not None:
            subject = render_template(template.subject, context)
            body = render_template(template.body, context)
        else:
            subject = render_template(fallback_subject, context)
            body = render_template(fallback_body, context)
        EmailSettingService().send(db, to_email, subject, body)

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
        recipients, skipped = self._resolve_recipients(db, payload)
        if not recipients:
            raise BadRequestException("No recipients matched the selected scope")

        result = self._send_all(db, recipients, payload.subject, payload.body)
        result.skipped = skipped
        return result

    def _send_all(self, db: Session, recipients: List[User], subject: str, body: str) -> SendEmailResultDto:
        email_service = EmailSettingService()
        result = SendEmailResultDto(recipients=len(recipients))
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
            if not to_email:
                result.failed += 1
                result.errors.append(f"{user.username}: no email address")
                continue
            try:
                email_service.send(db, to_email, subject_rendered, body_rendered)
                result.sent += 1
            except Exception as ex:
                result.failed += 1
                result.errors.append(f"{user.username}: {ex}")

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

    @staticmethod
    def _is_student(user: User) -> bool:
        role = getattr(user, "role", None)
        return role == "student" and user.is_active and user.email is not None
