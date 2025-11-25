from django.core.mail import send_mail
from rest_framework_simplejwt.tokens import RefreshToken


# ---------------- SEND OTP EMAIL -------------------
def send_otp_email(email, otp):
    subject = "Your OTP Code"
    message = f"Your OTP code is: {otp}"

    send_mail(
        subject,
        message,
        "no-reply@example.com",   # change to your sender email
        [email],
        fail_silently=False,
    )


# ---------------- GENERATE JWT TOKENS -------------------
def generate_jwt_tokens(user):
    refresh = RefreshToken.for_user(user)

    return {
        "refresh": str(refresh),
        "access": str(refresh.access_token),
    }
