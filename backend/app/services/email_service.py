"""Email delivery service supporting SMTP with development logging fallback."""
import logging
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from typing import Optional

from ..core.settings import settings

logger = logging.getLogger(__name__)


class EmailService:
    """Service for dispatching transactional and security emails."""

    def __init__(self):
        self.smtp_host = getattr(settings, "smtp_host", "")
        self.smtp_port = getattr(settings, "smtp_port", 587)
        self.smtp_user = getattr(settings, "smtp_user", "")
        self.smtp_password = getattr(settings, "smtp_password", "")
        self.smtp_tls = getattr(settings, "smtp_tls", True)
        self.email_from = getattr(settings, "email_from", "noreply@meridianhealth.ai")
        self.frontend_url = getattr(settings, "frontend_url", "http://localhost:3000")

    def send_password_reset_email(self, to_email: str, reset_token: str) -> bool:
        """Send password reset instructions with time-limited link."""
        reset_link = f"{self.frontend_url}/auth/reset-password?token={reset_token}"
        subject = "Reset Your Meridian Health Account Password"
        body_text = (
            f"Hello,\n\n"
            f"We received a request to reset the password for your Meridian Health account.\n"
            f"Click the link below to set a new password:\n\n"
            f"{reset_link}\n\n"
            f"This link will expire in 30 minutes. If you did not request this password reset, please ignore this email.\n\n"
            f"— The Meridian Clinical Team"
        )
        body_html = f"""
        <html>
          <body style="font-family: Arial, sans-serif; line-height: 1.6; color: #111B17; background-color: #F8FAF9; padding: 24px;">
            <div style="max-width: 500px; margin: 0 auto; background: #ffffff; border: 1px solid #DEE7E1; border-radius: 16px; padding: 28px;">
              <h2 style="color: #1B4332; margin-top: 0;">Meridian Health Assistant</h2>
              <p>Hello,</p>
              <p>We received a request to reset your password. Click the button below to choose a new password:</p>
              <div style="text-align: center; margin: 24px 0;">
                <a href="{reset_link}" style="background-color: #1B4332; color: #ffffff; padding: 12px 24px; text-decoration: none; border-radius: 10px; font-weight: bold; display: inline-block;">
                  Reset Password
                </a>
              </div>
              <p style="font-size: 12px; color: #7A8F85;">
                Or copy and paste this URL into your browser:<br/>
                <a href="{reset_link}" style="color: #1B4332;">{reset_link}</a>
              </p>
              <p style="font-size: 12px; color: #7A8F85; border-top: 1px solid #EBEBEB; padding-top: 16px;">
                This link will expire in 30 minutes. If you did not request a password reset, you can safely ignore this message.
              </p>
            </div>
          </body>
        </html>
        """
        return self._send_email(to_email, subject, body_text, body_html, log_context=f"Password Reset Link: {reset_link}")

    def send_security_alert_email(self, to_email: str, event_description: str) -> bool:
        """Send security notification (e.g. password changed, email updated)."""
        subject = "Security Alert: Meridian Account Updated"
        body_text = (
            f"Hello,\n\n"
            f"This is a security notification to confirm that: {event_description}.\n"
            f"If you did not perform this action, please contact support immediately.\n\n"
            f"— The Meridian Clinical Team"
        )
        return self._send_email(to_email, subject, body_text, log_context=f"Security Alert for {to_email}: {event_description}")

    def _send_email(
        self,
        to_email: str,
        subject: str,
        body_text: str,
        body_html: Optional[str] = None,
        log_context: Optional[str] = None,
    ) -> bool:
        """Internal helper to dispatch via SMTP or log to server in dev."""
        if not self.smtp_host:
            # Development fallback logging
            logger.info("SMTP unconfigured. [DEV EMAIL] To: %s | Subject: %s", to_email, subject)
            if log_context:
                logger.info("[DEV EMAIL ACTION] %s", log_context)
            return True

        try:
            msg = MIMEMultipart("alternative")
            msg["Subject"] = subject
            msg["From"] = self.email_from
            msg["To"] = to_email

            part1 = MIMEText(body_text, "plain")
            msg.attach(part1)

            if body_html:
                part2 = MIMEText(body_html, "html")
                msg.attach(part2)

            server = smtplib.SMTP(self.smtp_host, self.smtp_port, timeout=10)
            if self.smtp_tls:
                server.starttls()
            if self.smtp_user and self.smtp_password:
                server.login(self.smtp_user, self.smtp_password)
            server.sendmail(self.email_from, [to_email], msg.as_string())
            server.quit()
            logger.info("Email successfully sent to %s via SMTP.", to_email)
            return True
        except Exception as e:
            logger.error("Failed to send email to %s via SMTP: %s", to_email, e)
            return False


# Singleton instance
_email_service: Optional[EmailService] = None


def get_email_service() -> EmailService:
    """Get or create EmailService singleton."""
    global _email_service
    if _email_service is None:
        _email_service = EmailService()
    return _email_service
