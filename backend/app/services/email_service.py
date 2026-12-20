"""SMTP email delivery service for password reset & email verification (stdlib only).

Configure Gmail SMTP via backend/.env using a Google App Password:
    SMTP_HOST=smtp.gmail.com
    SMTP_PORT=587
    SMTP_USER=youraddress@gmail.com
    SMTP_PASSWORD=your_16_char_app_password
    FRONTEND_URL=http://localhost:5173
"""

from __future__ import annotations

import html
import logging
import smtplib
from email.message import EmailMessage

from app.core.config import get_settings

logger = logging.getLogger(__name__)


def _send_email(*, to_email: str, subject: str, text_body: str, html_body: str) -> bool:
    """Send an email via SMTP STARTTLS. Returns True on success, False if unconfigured/failed."""
    settings = get_settings()
    if not settings.smtp_configured:
        return False

    from_addr = settings.smtp_from_email.strip() or settings.smtp_user.strip()
    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = f"st.GigHouse <{from_addr}>"
    msg["To"] = to_email
    msg.set_content(text_body)
    msg.add_alternative(html_body, subtype="html")

    try:
        with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=15) as server:
            server.ehlo()
            if settings.smtp_use_tls:
                server.starttls()
                server.ehlo()
            server.login(settings.smtp_user.strip(), settings.smtp_password.strip())
            server.send_message(msg)
        return True
    except Exception as exc:  # pragma: no cover - network dependent
        logger.warning("SMTP send failed for %s: %s", to_email, exc.__class__.__name__)
        return False


def send_password_reset_email(*, to_email: str, full_name: str, reset_link: str, minutes: int) -> bool:
    safe_name = html.escape(full_name, quote=True)
    safe_link = html.escape(reset_link, quote=True)
    subject = "Reset your st.GigHouse password"
    text_body = (
        f"Hi {full_name},\n\n"
        f"We received a request to reset your st.GigHouse password.\n"
        f"Open this link within {minutes} minutes to set a new password:\n\n"
        f"{reset_link}\n\n"
        f"If you did not request this, you can safely ignore this email.\n"
        f"— st.GigHouse Team"
    )
    html_body = f"""
    <div style="font-family:Inter,Arial,sans-serif;max-width:520px;margin:0 auto;padding:24px;
                border:1px solid #e5e7eb;border-radius:16px;background:#ffffff;color:#111827;">
      <h2 style="margin:0 0 8px;color:#dc2626;">st.GigHouse</h2>
      <p style="font-size:15px;">Hi <strong>{safe_name}</strong>,</p>
      <p style="font-size:14px;color:#374151;line-height:1.5;">
        We received a request to reset your password. Click the button below within
        <strong>{minutes} minutes</strong> to choose and confirm a new password.
      </p>
      <p style="margin:24px 0;">
        <a href="{safe_link}"
           style="display:inline-block;background:#dc2626;color:#ffffff;text-decoration:none;
                  font-weight:600;padding:12px 24px;border-radius:10px;font-size:14px;">
          Reset Password
        </a>
      </p>
      <p style="font-size:12px;color:#6b7280;word-break:break-all;">
        Or copy this link into your browser:<br />{safe_link}
      </p>
      <hr style="border:none;border-top:1px solid #e5e7eb;margin:20px 0;" />
      <p style="font-size:11px;color:#9ca3af;margin:0;">
        If you didn&apos;t request a password reset, you can safely ignore this email.
      </p>
    </div>
    """
    return _send_email(to_email=to_email, subject=subject, text_body=text_body, html_body=html_body)


def send_verification_email(*, to_email: str, full_name: str, verify_link: str) -> bool:
    safe_name = html.escape(full_name, quote=True)
    safe_link = html.escape(verify_link, quote=True)
    subject = "Verify your st.GigHouse email"
    text_body = (
        f"Hi {full_name},\n\n"
        f"Welcome to st.GigHouse! Verify your email by opening:\n\n{verify_link}\n"
    )
    html_body = f"""
    <div style="font-family:Inter,Arial,sans-serif;max-width:520px;margin:0 auto;padding:24px;
                border:1px solid #e5e7eb;border-radius:16px;background:#ffffff;color:#111827;">
      <h2 style="margin:0 0 8px;color:#dc2626;">st.GigHouse</h2>
      <p style="font-size:14px;">Hi <strong>{safe_name}</strong>, verify your email address:</p>
      <p style="margin:20px 0;">
        <a href="{safe_link}"
           style="display:inline-block;background:#dc2626;color:#ffffff;text-decoration:none;
                  font-weight:600;padding:12px 24px;border-radius:10px;font-size:14px;">
          Verify Email
        </a>
      </p>
    </div>
    """
    return _send_email(to_email=to_email, subject=subject, text_body=text_body, html_body=html_body)
