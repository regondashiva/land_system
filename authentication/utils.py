"""Utilities for sending OTP via email."""
from django.core.mail import send_mail
from django.conf import settings


def send_otp_email_sync(email, otp_code, purpose='VERIFICATION'):
    """
    Send OTP via email synchronously.
    Uses Celery task if available, otherwise sends directly.
    """
    subject = f'Land Registry - OTP for {purpose}'
    message = (
        f'Your OTP code is: {otp_code}\n\n'
        f'This code expires in 10 minutes. Do not share it with anyone.\n\n'
        f'- Land Registry System'
    )
    try:
        # Try Celery first
        from notifications.tasks import send_otp_email
        send_otp_email.delay(email, otp_code, purpose)
        return True
    except Exception:
        pass
    try:
        send_mail(
            subject,
            message,
            getattr(settings, 'DEFAULT_FROM_EMAIL', 'noreply@landregistry.local'),
            [email],
            fail_silently=True,
        )
        return True
    except Exception:
        return False
