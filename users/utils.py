import random
from datetime import timedelta

from django.core.mail import send_mail
from django.conf import settings
from django.utils import timezone

from .models import OTP


def send_otp_email(user):

    otp_code = str(random.randint(100000, 999999))

    # Invalidate previous OTP
    OTP.objects.filter(
        user=user,
        is_used=False
    ).update(is_used=True)

    # Create new OTP
    otp = OTP.objects.create(
        user=user,
        otp_code=otp_code,
        expires_at=timezone.now() + timedelta(minutes=5)
    )

    try:
        send_mail(
            subject='Password Reset OTP',
            message=f"""
Hello {user.username},

Your password reset OTP is: {otp_code}

This OTP will expire in 5 minutes.

Do not share this OTP with anyone.

Thank you.
            """,
            from_email=settings.EMAIL_HOST_USER,
            recipient_list=[user.email],
            fail_silently=False
        )

    except Exception:
        otp.delete()
        raise

    return otp