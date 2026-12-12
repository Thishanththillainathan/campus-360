import logging
from dataclasses import dataclass
from typing import Protocol
from uuid import uuid4

import httpx

from app.core.config import settings

logger = logging.getLogger("campus360.email")

MOCK_SENT_EMAILS: list[dict] = []


def sanitize_header_text(value: str) -> str:
    """Strip CR/LF characters to prevent SMTP/MIME email header injection."""
    return " ".join(value.replace("\r", " ").replace("\n", " ").split())


@dataclass(frozen=True)
class EmailSendResult:
    success: bool
    mode: str  # "resend" | "mock"
    provider_message_id: str | None = None
    error: str | None = None


class EmailProvider(Protocol):
    mode: str

    def send(
        self,
        *,
        to_email: str,
        subject: str,
        html_body: str,
        text_body: str,
    ) -> EmailSendResult: ...


class MockEmailProvider:
    """In-memory safe mock provider for local development and automated testing."""

    mode = "mock"

    def send(
        self,
        *,
        to_email: str,
        subject: str,
        html_body: str,
        text_body: str,
    ) -> EmailSendResult:
        msg_id = f"mock_{uuid4().hex[:16]}"
        MOCK_SENT_EMAILS.append(
            {
                "id": msg_id,
                "from": sanitize_header_text(settings.EMAIL_FROM),
                "to": sanitize_header_text(to_email),
                "subject": sanitize_header_text(subject),
                "html": html_body,
                "text": text_body,
            }
        )
        # Never log bodies or raw action tokens
        logger.info("Mock email recorded: id=%s subject=%s", msg_id, sanitize_header_text(subject))
        return EmailSendResult(success=True, mode="mock", provider_message_id=msg_id)


class ResendEmailProvider:
    """Official Resend REST API email provider using httpx."""

    mode = "resend"
    ENDPOINT = "https://api.resend.com/emails"

    def __init__(self, api_key: str, from_address: str) -> None:
        self.api_key = api_key
        self.from_address = sanitize_header_text(from_address)

    def send(
        self,
        *,
        to_email: str,
        subject: str,
        html_body: str,
        text_body: str,
    ) -> EmailSendResult:
        if not self.api_key.strip():
            return EmailSendResult(
                success=False,
                mode="resend",
                error="RESEND_API_KEY is not configured.",
            )

        payload = {
            "from": self.from_address,
            "to": [sanitize_header_text(to_email)],
            "subject": sanitize_header_text(subject),
            "html": html_body,
            "text": text_body,
        }
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
        try:
            with httpx.Client(timeout=10.0) as client:
                response = client.post(self.ENDPOINT, json=payload, headers=headers)
            if 200 <= response.status_code < 300:
                data = response.json()
                return EmailSendResult(
                    success=True,
                    mode="resend",
                    provider_message_id=str(data.get("id", "")),
                )
            return EmailSendResult(
                success=False,
                mode="resend",
                error=f"Resend API returned status {response.status_code}",
            )
        except Exception as exc:
            logger.warning("Resend delivery failed: %s", type(exc).__name__)
            return EmailSendResult(
                success=False,
                mode="resend",
                error=f"Delivery error: {type(exc).__name__}",
            )


def get_email_provider() -> EmailProvider:
    if settings.effective_email_mode == "resend":
        return ResendEmailProvider(
            api_key=settings.RESEND_API_KEY,
            from_address=settings.EMAIL_FROM,
        )
    return MockEmailProvider()


def clear_mock_outbox() -> None:
    MOCK_SENT_EMAILS.clear()
