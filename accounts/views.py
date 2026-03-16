from datetime import datetime

from django.contrib.auth import get_user_model, authenticate
from django.contrib.auth.models import update_last_login
from django.contrib.auth.hashers import make_password
from django.core.mail import send_mail
from django.db import IntegrityError
from django.conf import settings

from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework import status

from rest_framework_simplejwt.tokens import RefreshToken, AccessToken, UntypedToken

from .serializers import RegisterSerializer
from .utils import (
    generate_email_verification_token,
    send_verification_email,
    generate_password_reset_token,
    send_password_reset_email,
)

User = get_user_model()


# --------------------------
# Helper: Send verification email
# --------------------------
def send_verification_email_helper(user, request):
    token = generate_email_verification_token(user)
    verification_link = f"{request.scheme}://{request.get_host()}/api/auth/verify-email/?token={token}"
    subject = "Verify your email"
    message = f"Hi {user.username},\nClick here to verify your email:\n{verification_link}"
    send_mail(subject, message, settings.DEFAULT_FROM_EMAIL, [user.email])
    print(f"📧 Verification email sent to {user.email}:\n{verification_link}")


# --------------------------
# Register new user
# --------------------------
@api_view(["POST"])
def register(request):
    serializer = RegisterSerializer(data=request.data)
    if serializer.is_valid():
        try:
            user = serializer.save(is_active=False)  # inactive until email verification
            send_verification_email(user)
            print(f"✅ User registered: {user.username} ({user.email})")
            return Response(
                {"message": "User registered. Check your email to verify your account."},
                status=status.HTTP_201_CREATED
            )
        except IntegrityError as e:
            if "username" in str(e):
                return Response({"error": "Username already taken"}, status=400)
            elif "email" in str(e):
                return Response({"error": "Email already registered"}, status=400)
            else:
                return Response({"error": "Something went wrong"}, status=400)
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


# --------------------------
# Login
# --------------------------
@api_view(["POST"])
def login(request):
    email = request.data.get("email")
    password = request.data.get("password")
    if not email or not password:
        return Response({"error": "Email and password are required"}, status=400)

    user = authenticate(email=email, password=password)
    if not user:
        return Response({"error": "Invalid email or password"}, status=401)
    if not user.is_active:
        return Response({"error": "Account is inactive. Verify your email."}, status=403)

    update_last_login(None, user)
    refresh = RefreshToken.for_user(user)
    access = refresh.access_token

    return Response({
        "message": "Login successful",
        "tokens": {
            "access": str(access),
            "refresh": str(refresh),
            "access_expires_at": datetime.fromtimestamp(access["exp"]),
            "refresh_expires_at": datetime.fromtimestamp(refresh["exp"])
        },
        "user": {
            "id": user.id,
            "username": user.username,
            "email": user.email,
            "is_active": user.is_active,
            "is_verified": getattr(user, "is_verified", False),
            "is_staff": user.is_staff,
            "is_superuser": user.is_superuser,
            "date_joined": user.date_joined,
            "last_login": user.last_login
        }
    }, status=200)
# --------------------------
# Get current user info
# --------------------------
@api_view(["GET"])
@permission_classes([IsAuthenticated])
def me(request):
    user = request.user
    return Response({
        "id": user.id,
        "username": user.username,
        "email": user.email,
        "is_verified": getattr(user, "is_verified", False),
        "is_active": user.is_active
    })


# --------------------------
# Verify email
# --------------------------
@api_view(["POST"])
def verify_email(request):
    token = request.data.get("token")  # read from POST JSON
    if not token:
        return Response({"error": "Token is required"}, status=400)

    try:
        payload = AccessToken(token)
        if not payload.get("verify"):
            return Response({"error": "Invalid verification token"}, status=400)

        user_id = payload["user_id"]
        user = User.objects.get(id=user_id)

        if user.is_verified:
            return Response({"success": True, "message": "Email already verified"})

        user.is_verified = True
        user.is_active = True
        user.save()

        return Response({"success": True, "message": "Email verified successfully"})

    except Exception:
        return Response({"error": "Invalid or expired token"}, status=400)
# --------------------------
# Resend verification email
# --------------------------
@api_view(["POST"])
def resend_verification(request):
    email = request.data.get("email")
    try:
        user = User.objects.get(email=email)
        if user.is_verified:
            return Response({"message": "Email already verified"}, status=400)
        send_verification_email(user, request)
        return Response({"message": "Verification email sent"})
    except User.DoesNotExist:
        return Response({"message": "User not found"}, status=404)


# --------------------------
# Forgot password
# --------------------------
@api_view(["POST"])
def forgot_password(request):
    email = request.data.get("email")
    if not email:
        return Response({"error": "Email is required"}, status=400)

    try:
        user = User.objects.get(email=email)
        send_password_reset_email(user)
    except User.DoesNotExist:
        pass  # Do not reveal existence

    return Response({"message": "If that email exists, a password reset link has been sent."})


# --------------------------
# Reset password
# --------------------------
@api_view(["POST"])
def reset_password(request):
    token = request.data.get("token")
    password = request.data.get("password")
    if not token or not password:
        return Response({"error": "Token and password required"}, status=400)

    try:
        untoken = UntypedToken(token)
        user_id = untoken["user_id"]
        user = User.objects.get(id=user_id)
        user.password = make_password(password)
        user.save()
        return Response({"message": "Password reset successful"})
    except Exception:
        return Response({"error": "Invalid or expired token"}, status=400)


# --------------------------
# Logout
# --------------------------
@api_view(["POST"])
@permission_classes([IsAuthenticated])
def logout(request):
    try:
        refresh_token = request.data.get("refresh")
        token = RefreshToken(refresh_token)
        token.blacklist()
        return Response({"message": "Logged out successfully"}, status=205)
    except Exception:
        return Response({"error": "Invalid token"}, status=400)