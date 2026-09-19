import logging
import re
import smtplib
from dataclasses import dataclass
from email.message import EmailMessage
from typing import Optional

from app.core.exceptions import BadRequestException

logger = logging.getLogger(__name__)

_SMTP_STATUS_PREFIX_RE = re.compile(r"^\d{1,3}(?:\.\d{1,3}){0,3}[-]?\s*,?\s*")
_SMTP_REFUSED_TAG_RE = re.compile(r"\s*[-—–]\s*gsmtp\s*$", re.IGNORECASE)
_SMTP_LOG_TOKEN_RE = re.compile(r"\s+[a-zA-Z0-9._-]{16,}(?:\s*[-—–]\s*[a-zA-Z0-9._-]+)?\s*$")


@dataclass
class SmtpConfig:
    server: str
    port: int
    username: str
    password: str
    sender_email: str
    sender_name: str


def _unwrap_bytes_repr(text: str) -> str:
    match = re.match(r"^\s*b?([\"'])(.*)\1\s*$", text, re.DOTALL)
    return match.group(2) if match else text


def _clean_smtp_line(line: str) -> str:
    line = _unwrap_bytes_repr(line)
    line = _SMTP_STATUS_PREFIX_RE.sub("", line).strip()
    line = _unwrap_bytes_repr(line)
    line = _SMTP_STATUS_PREFIX_RE.sub("", line).strip()
    line = _SMTP_LOG_TOKEN_RE.sub("", line).strip()
    line = _SMTP_REFUSED_TAG_RE.sub("", line).strip()
    return line


def _readable_smtp_error(ex: Exception) -> str:
    if isinstance(ex, smtplib.SMTPRecipientsRefused):
        messages = [v.decode("utf-8", "replace") for _, v in ex.recipients.values()]
        return "; ".join(m for m in (_clean_smtp_line(m) for m in messages) if m)

    raw = getattr(ex, "smtp_error", None)
    if raw is None:
        return _unwrap_bytes_repr(str(ex))

    text = raw.decode("utf-8", "replace") if isinstance(raw, bytes) else str(raw)
    lines = [_clean_smtp_line(line) for line in text.splitlines()]
    lines = [line for line in lines if line]
    seen = set()
    unique = []
    for line in lines:
        if line not in seen:
            seen.add(line)
            unique.append(line)
    return " ".join(unique) or str(ex)


def _friendly_smtp_message(ex: Exception) -> str:
    detail = _readable_smtp_error(ex)

    if isinstance(ex, smtplib.SMTPAuthenticationError):
        prefix = f"SMTP authentication failed (code {ex.smtp_code})" if ex.smtp_code else "SMTP authentication failed"
        hint = (
            "Check the SMTP username and password. For Gmail, enable 2-Step Verification and use a "
            "16-character App Password (not your normal account password)."
        )
        detail = _readable_smtp_error(ex)
        return f"{prefix}: {detail} {hint}" if detail else f"{prefix}. {hint}"
    elif isinstance(ex, smtplib.SMTPRecipientsRefused):
        prefix = "SMTP server refused the recipient address(es)"
    elif isinstance(ex, smtplib.SMTPSenderRefused):
        prefix = "SMTP server refused the sender address"
    elif isinstance(ex, smtplib.SMTPDataError):
        prefix = "SMTP server rejected the email data"
    elif isinstance(ex, smtplib.SMTPServerDisconnected):
        prefix = "SMTP server disconnected before the email could be sent"
    elif isinstance(ex, (ConnectionError, TimeoutError, OSError)):
        prefix = "Could not connect to the SMTP server"
    else:
        prefix = "SMTP error"

    if detail:
        return f"{prefix}: {detail}"
    smtp_code = getattr(ex, "smtp_code", None)
    if isinstance(ex, smtplib.SMTPException) and smtp_code:
        return f"{prefix}: received SMTP error code {smtp_code}"
    extra = str(ex).strip()
    return f"{prefix}: {extra}" if extra else prefix


class EmailClient:
    TIMEOUT = 15

    def __init__(self, config: SmtpConfig):
        self._config = config

    @property
    def config(self) -> SmtpConfig:
        return self._config

    def _connect(self):
        if self._config.port == 465:
            server = smtplib.SMTP_SSL(self._config.server, self._config.port, timeout=self.TIMEOUT)
        else:
            server = smtplib.SMTP(self._config.server, self._config.port, timeout=self.TIMEOUT)
            server.ehlo()
            try:
                if server.has_extn("STARTTLS"):
                    server.starttls()
                    server.ehlo()
                elif self._config.port == 587:
                    # Port 587 typically requires STARTTLS; try anyway
                    server.starttls()
                    server.ehlo()
            except smtplib.SMTPException as e:
                # STARTTLS not available or failed; continue without TLS for port 25/plain
                logger.warning(f"STARTTLS failed on {self._config.server}:{self._config.port}: {e}; continuing without TLS")
        if self._config.username:
            server.login(self._config.username, self._config.password)
        return server

    def send(self, to_email: str, subject: str, body_text: str = "", body_html: Optional[str] = None) -> bool:
        msg = EmailMessage()
        msg["From"] = f"{self._config.sender_name} <{self._config.sender_email}>"
        msg["To"] = to_email
        msg["Subject"] = subject
        if body_html:
            msg.set_content(body_text or "")
            msg.add_alternative(body_html, subtype="html")
        else:
            msg.set_content(body_text or "")
        try:
            with self._connect() as server:
                server.send_message(msg)
            return True
        except (smtplib.SMTPException, OSError, ValueError) as ex:
            logger.error(f"Email send failed: {ex}")
            raise BadRequestException(_friendly_smtp_message(ex))

    def test_connection(self) -> bool:
        try:
            server = self._connect()
            server.quit()
            return True
        except (smtplib.SMTPException, OSError, ValueError) as ex:
            logger.error(f"SMTP connection test failed: {ex}")
            raise BadRequestException(_friendly_smtp_message(ex))
