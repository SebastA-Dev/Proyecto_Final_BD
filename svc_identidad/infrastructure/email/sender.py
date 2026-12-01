"""
Adaptadores de envío de correo para flujos de seguridad e identidad.
"""
from abc import ABC, abstractmethod
import logging
import os

from django.core.mail import send_mail

logger = logging.getLogger(__name__)


class EmailSenderInterface(ABC):
    @abstractmethod
    def send_password_reset(self, to_email: str, username: str, token: str, reset_url: str) -> None:
        pass


class ConsoleEmailSender(EmailSenderInterface):
    """Adaptador seguro para desarrollo local y pruebas sin servidor SMTP externo."""

    last_sent: dict | None = None

    def send_password_reset(self, to_email: str, username: str, token: str, reset_url: str) -> None:
        ConsoleEmailSender.last_sent = {
            "to_email": to_email,
            "username": username,
            "token": token,
            "reset_url": reset_url,
        }
        logger.info(
            "Password reset email simulated for user=%s to=%s url=%s",
            username,
            to_email,
            reset_url,
        )


class SmtpEmailSender(EmailSenderInterface):
    """Adaptador SMTP usando django.core.mail."""

    def send_password_reset(self, to_email: str, username: str, token: str, reset_url: str) -> None:
        from_email = os.environ.get("DEFAULT_FROM_EMAIL", "no-reply@empresa.local")
        subject = "Restablecimiento de contraseña corporativa"
        message = (
            f"Hola {username},\n\n"
            f"Recibimos una solicitud para restablecer tu contraseña.\n"
            f"Usa el siguiente enlace (válido por 30 minutos):\n{reset_url}\n\n"
            f"Si no realizaste esta solicitud, ignora este mensaje."
        )
        send_mail(subject, message, from_email, [to_email], fail_silently=False)


def get_email_sender() -> EmailSenderInterface:
    if os.environ.get("EMAIL_HOST", "").strip():
        return SmtpEmailSender()
    return ConsoleEmailSender()
