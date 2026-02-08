"""Celery tasks for notifications and alerts."""
from celery import shared_task
from django.core.mail import send_mail
from django.conf import settings
from django.contrib.auth import get_user_model

User = get_user_model()


@shared_task(bind=True, max_retries=3)
def send_otp_email(self, email, otp_code, purpose='VERIFICATION'):
    """Send OTP via email."""
    try:
        subject = f'Land Registry - OTP for {purpose}'
        message = (
            f'Your OTP code is: {otp_code}\n\n'
            f'This code expires in 10 minutes. Do not share it with anyone.\n\n'
            f'- Land Registry System'
        )
        send_mail(
            subject,
            message,
            getattr(settings, 'DEFAULT_FROM_EMAIL', 'noreply@landregistry.local'),
            [email],
            fail_silently=False,
        )
        return True
    except Exception as exc:
        self.retry(exc=exc, countdown=60)


@shared_task
def send_mutation_notification(recipient_id, title, message, notification_type='MUTATION', metadata=None):
    """Create in-app notification for mutation events."""
    try:
        from notifications.models import Notification
        user = User.objects.get(id=recipient_id)
        Notification.objects.create(
            recipient=user,
            title=title,
            message=message,
            notification_type=notification_type,
            metadata=metadata or {}
        )
        return True
    except Exception as e:
        return False


@shared_task
def send_mutation_email_alert(recipient_id, subject, body):
    """Send email alert for mutation events (optional)."""
    try:
        user = User.objects.get(id=recipient_id)
        send_mail(
            subject,
            body,
            getattr(settings, 'DEFAULT_FROM_EMAIL', 'noreply@landregistry.local'),
            [user.email],
            fail_silently=True,
        )
        return True
    except Exception:
        return False
