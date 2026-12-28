import logging
import smtplib
from email.message import EmailMessage

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.notification import Notification, NotificationType
from app.models.user import User


logger = logging.getLogger(__name__)


def create_notification(
    db: Session,
    user: User,
    notification_type: NotificationType,
    title: str,
    message: str,
) -> Notification:
    notification = Notification(
        user_id=user.id,
        notification_type=notification_type,
        title=title,
        message=message,
        is_read=False,
    )
    db.add(notification)
    db.commit()
    db.refresh(notification)

    settings = get_settings()
    if settings.smtp_host:
        try:
            email = EmailMessage()
            email["Subject"] = title
            email["From"] = settings.smtp_from_email
            email["To"] = user.email
            email.set_content(message)

            with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=10) as smtp:
                if settings.smtp_use_tls:
                    smtp.starttls()
                if settings.smtp_username:
                    smtp.login(settings.smtp_username, settings.smtp_password or "")
                smtp.send_message(email)
        except (smtplib.SMTPException, OSError, TimeoutError) as exc:
            logger.warning("Notification email could not be delivered: %s", type(exc).__name__)
    else:
        logger.info(
            "Development notification stored for user %s: %s",
            user.id,
            title,
        )
    return notification
