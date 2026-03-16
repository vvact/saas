from rest_framework_simplejwt.tokens import AccessToken
from datetime import timedelta
from django.conf import settings
from django.core.mail import EmailMultiAlternatives

# Safe default frontend URL
FRONTEND_URL = getattr(settings, "FRONTEND_URL", "http://localhost:3000")


def generate_email_verification_token(user):
    """
    Generate a JWT token that expires in 1 day for email verification.
    """
    token = AccessToken.for_user(user)
    token.set_exp(lifetime=timedelta(days=1))
    token["verify"] = True
    return str(token)


def send_verification_email(user):
    """
    Send verification email with clickable button to user's email.
    """
    token = generate_email_verification_token(user)
    verify_url = f"{FRONTEND_URL}/verify?token={token}"

    subject = "Verify your email"
    from_email = settings.DEFAULT_FROM_EMAIL
    to_email = [user.email]

    # Plain text fallback
    text_content = f"""
Hi {user.username},

Thank you for registering.

Please verify your email by clicking the link below:

{verify_url}

This link will expire in 24 hours.

If you did not register, you can ignore this email.
"""

    # HTML content with clickable button
    html_content = f"""
<html>
  <body style="font-family: Arial, sans-serif; line-height: 1.6;">
    <p>Hi {user.username},</p>
    <p>Thank you for registering.</p>
    <p style="text-align: center; margin: 30px 0;">
      <a href="{verify_url}" style="
          background-color: #2563EB;
          color: white;
          padding: 12px 24px;
          text-decoration: none;
          border-radius: 6px;
          font-weight: bold;
          display: inline-block;
      ">Verify Email</a>
    </p>
    <p>This link will expire in 24 hours.</p>
    <p>If you did not register, you can ignore this email.</p>
  </body>
</html>
"""

    email = EmailMultiAlternatives(subject, text_content, from_email, to_email)
    email.attach_alternative(html_content, "text/html")
    email.send(fail_silently=False)


def generate_password_reset_token(user):
    """
    Generate JWT token for password reset (expires in 1 hour).
    """
    token = AccessToken.for_user(user)
    token.set_exp(lifetime=timedelta(hours=1))
    token["reset"] = True
    return str(token)


def send_password_reset_email(user):
    """
    Send password reset email with clickable button.
    """
    token = generate_password_reset_token(user)
    reset_url = f"{FRONTEND_URL}/reset-password?token={token}"

    subject = "Reset your password"
    from_email = settings.DEFAULT_FROM_EMAIL
    to_email = [user.email]

    text_content = f"""
Hi {user.username},

You requested to reset your password.

Click the link below to set a new password:

{reset_url}

This link will expire in 1 hour.

If you did not request this, you can ignore this email.
"""

    html_content = f"""
<html>
  <body style="font-family: Arial, sans-serif; line-height: 1.6;">
    <p>Hi {user.username},</p>
    <p>You requested to reset your password.</p>
    <p style="text-align: center; margin: 30px 0;">
      <a href="{reset_url}" style="
          background-color: #2563EB;
          color: white;
          padding: 12px 24px;
          text-decoration: none;
          border-radius: 6px;
          font-weight: bold;
          display: inline-block;
      ">Reset Password</a>
    </p>
    <p>This link will expire in 1 hour.</p>
    <p>If you did not request this, you can ignore this email.</p>
  </body>
</html>
"""

    email = EmailMultiAlternatives(subject, text_content, from_email, to_email)
    email.attach_alternative(html_content, "text/html")
    email.send(fail_silently=False)