from dataclasses import dataclass
from datetime import datetime, timezone
from email.message import EmailMessage
import logging
import smtplib

from app.core.config import get_settings

logger = logging.getLogger("lilly.email")


@dataclass
class SentEmailRecord:
    to: str
    subject: str
    body: str
    sent_at: datetime


class EmailService:
    """Sends transactional and reminder emails via SMTP or records them in dev mode."""

    def __init__(self) -> None:
        self.outbox: list[SentEmailRecord] = []

    def send_email(self, to_email: str, subject: str, body: str) -> bool:
        settings = get_settings()
        if not settings.email_enabled:
            logger.info("Email [dev-mode] to=%s subject=%r", to_email, subject)
            self.outbox.append(
                SentEmailRecord(
                    to=to_email,
                    subject=subject,
                    body=body,
                    sent_at=datetime.now(timezone.utc),
                )
            )
            return True

        msg = EmailMessage()
        msg["Subject"] = subject
        msg["From"] = settings.smtp_from
        msg["To"] = to_email
        msg.set_content(body)

        try:
            with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=10) as server:
                if settings.smtp_use_tls:
                    server.starttls()
                if settings.smtp_username:
                    server.login(settings.smtp_username, settings.smtp_password)
                server.send_message(msg)
            logger.info("Email [smtp] sent to=%s subject=%r", to_email, subject)
            return True
        except Exception:
            logger.exception("Failed sending email to=%s subject=%r", to_email, subject)
            return False


email_service = EmailService()
