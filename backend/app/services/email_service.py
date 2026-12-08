from __future__ import annotations

import smtplib
from email.message import EmailMessage
from typing import Optional, Tuple

import httpx

from app.core.config import settings
from app.core.logging import logger


def send_email(to_email: str, subject: str, body: str) -> Tuple[bool, Optional[str]]:
    """
    Dispatch email according to EMAIL_MODE:
    - 'log': logs message and succeeds (in-app / log-only mode)
    - 'resend': sends via Resend HTTP API
    - 'smtp': sends via SMTP
    """
    mode = settings.EMAIL_MODE.lower().strip()

    if mode == "log":
        logger.info(f"[EMAIL LOG-ONLY] To={to_email} | Subject={subject} | Body={body}")
        return True, None

    if mode == "resend":
        if not settings.RESEND_API_KEY:
            return False, "RESEND_API_KEY is not configured."
        try:
            resp = httpx.post(
                "https://api.resend.com/emails",
                headers={"Authorization": f"Bearer {settings.RESEND_API_KEY}"},
                json={
                    "from": settings.EMAIL_FROM,
                    "to": [to_email],
                    "subject": subject,
                    "text": body,
                },
                timeout=10.0,
            )
            if resp.status_code in (200, 201):
                return True, None
            return False, f"Resend error {resp.status_code}: {resp.text}"
        except Exception as exc:
            return False, str(exc)

    if mode == "smtp":
        if not settings.SMTP_HOST:
            return False, "SMTP_HOST is not configured."
        try:
            msg = EmailMessage()
            msg["Subject"] = subject
            msg["From"] = settings.EMAIL_FROM
            msg["To"] = to_email
            msg.set_content(body)

            with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT, timeout=10) as server:
                if settings.SMTP_USE_TLS:
                    server.starttls()
                if settings.SMTP_USER and settings.SMTP_PASSWORD:
                    server.login(settings.SMTP_USER, settings.SMTP_PASSWORD)
                server.send_message(msg)
            return True, None
        except Exception as exc:
            return False, str(exc)

    return False, f"Unsupported EMAIL_MODE: {settings.EMAIL_MODE}"
