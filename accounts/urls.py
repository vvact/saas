from django.urls import path
from .views import (
    register,
    login,
    me,
    verify_email,
    resend_verification,
    forgot_password,
    reset_password,
    logout,
)

urlpatterns = [
    path("register/", register, name="register"),
    path("login/", login, name="login"),
    path("me/", me, name="me"),
    path("verify-email/", verify_email, name="verify-email"),

    path("resend-verification/", resend_verification, name="resend-verification"),
    path("forgot-password/", forgot_password, name="forgot-password"),
    path("reset-password/", reset_password, name="reset-password"),
    path("logout/", logout, name="logout"),
]