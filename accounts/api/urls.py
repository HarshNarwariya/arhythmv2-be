from django.urls import path

from accounts.api.views import auth as auth_views

urlpatterns = [
    path(
        "username-available/",
        auth_views.UsernameAvailabilityView.as_view(),
        name="auth-username-available",
    ),
    path("register/", auth_views.RegisterView.as_view(), name="auth-register"),
    path(
        "verify-registration/",
        auth_views.VerifyRegistrationView.as_view(),
        name="auth-verify-registration",
    ),
    path("login/", auth_views.LoginView.as_view(), name="auth-login"),
    path(
        "forgot-password/",
        auth_views.ForgotPasswordView.as_view(),
        name="auth-forgot-password",
    ),
    path(
        "reset-password/",
        auth_views.ResetPasswordView.as_view(),
        name="auth-reset-password",
    ),
    path("resend-otp/", auth_views.ResendOTPView.as_view(), name="auth-resend-otp"),
]