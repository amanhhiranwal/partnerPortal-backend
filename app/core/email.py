import logging
import smtplib
from email.message import EmailMessage

from app.core.config import settings

logger = logging.getLogger("uvicorn.error")


def send_password_reset_email(to_email: str, reset_url: str, expires_minutes: int) -> None:
    """Send password reset email via SMTP if configured, otherwise log the link for local dev."""
    if not settings.smtp_host:
        logger.info(
            "[DEV EMAIL] Password reset link for %s (valid %d min): %s",
            to_email,
            expires_minutes,
            reset_url,
        )
        return

    msg = EmailMessage()
    msg["Subject"] = f"Reset your {settings.app_name} password"
    msg["From"] = settings.email_from
    msg["To"] = to_email
    msg.set_content(
        f"We received a request to reset your password.\n\n"
        f"Use this link within {expires_minutes} minutes:\n{reset_url}\n\n"
        f"If you did not request this, you can safely ignore this email."
    )
    msg.add_alternative(
        f"""
        <p>We received a request to reset your <strong>{settings.app_name}</strong> password.</p>
        <p>
          <a href="{reset_url}" style="display:inline-block;padding:10px 20px;background:#1d2d4f;color:#ffffff;text-decoration:none;border-radius:6px;">
            Reset password
          </a>
        </p>
        <p>This link expires in {expires_minutes} minutes and can only be used once.</p>
        <p style="color:#6b7280;font-size:12px;">If you did not request this, you can safely ignore this email.</p>
        """,
        subtype="html",
    )

    with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=15) as server:
        if settings.smtp_use_tls:
            server.starttls()
        if settings.smtp_user and settings.smtp_password:
            server.login(settings.smtp_user, settings.smtp_password)
        server.send_message(msg)
