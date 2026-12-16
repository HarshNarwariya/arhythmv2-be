from django.contrib.auth import authenticate, get_user_model
from django.contrib.auth.hashers import make_password
from django.db import transaction
from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken

from accounts.api.serializers.auth import (
    ForgotPasswordSerializer,
    LoginSerializer,
    RegisterSerializer,
    ResendOTPSerializer,
    ResetPasswordSerializer,
    UserSerializer,
    VerifyRegistrationSerializer,
)
from accounts.models import EmailOTP, PendingRegistration
from accounts.services.otp_service import OTPError, issue_otp, verify_otp


def _tokens_for_user(user) -> dict:
    refresh = RefreshToken.for_user(user)
    return {
        "access": str(refresh.access_token),
        "refresh": str(refresh),
        "user": UserSerializer(user).data,
    }


def _lookup_user_by_login(login: str):
    if "@" in login:
        return get_user_model().objects.filter(email__iexact=login).first()
    return get_user_model().objects.filter(username__iexact=login).first()


class RegisterView(APIView):
    permission_classes = [AllowAny]

    @transaction.atomic
    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        email = data["email"]
        username = data["username"]

        if PendingRegistration.objects.filter(username__iexact=username).exclude(
            email=email
        ).exists():
            return Response(
                {"detail": "This username is already pending or taken."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        PendingRegistration.objects.update_or_create(
            email=email,
            defaults={
                "username": username,
                "password": make_password(data["password"]),
            },
        )

        issue_otp(email=email, purpose=EmailOTP.Purpose.REGISTER)
        return Response(
            {"message": "Verification code sent to your email."},
            status=status.HTTP_201_CREATED,
        )


class VerifyRegistrationView(APIView):
    permission_classes = [AllowAny]

    @transaction.atomic
    def post(self, request):
        serializer = VerifyRegistrationSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        email = serializer.validated_data["email"]
        otp = serializer.validated_data["otp"]

        try:
            verify_otp(email=email, purpose=EmailOTP.Purpose.REGISTER, otp_code=otp)
        except OTPError as exc:
            return Response({"detail": exc.message, "code": exc.code}, status=400)

        pending = PendingRegistration.objects.filter(email__iexact=email).first()
        if not pending:
            return Response(
                {"detail": "No pending registration for this email."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if get_user_model().objects.filter(username__iexact=pending.username).exists():
            pending.delete()
            return Response(
                {"detail": "Username is no longer available."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        user = get_user_model()(
            username=pending.username,
            email=pending.email,
            password=pending.password,
            is_active=True,
        )
        user.save()

        pending.delete()
        return Response(_tokens_for_user(user), status=status.HTTP_201_CREATED)


class LoginView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        login = serializer.validated_data["login"]
        password = serializer.validated_data["password"]

        user = _lookup_user_by_login(login)
        if not user:
            return Response(
                {"detail": "Invalid credentials."},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        authenticated = authenticate(
            request,
            username=user.username,
            password=password,
        )
        if not authenticated:
            return Response(
                {"detail": "Invalid credentials."},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        return Response(_tokens_for_user(authenticated))


class ForgotPasswordView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = ForgotPasswordSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        email = serializer.validated_data["email"]
        issue_otp(email=email, purpose=EmailOTP.Purpose.PASSWORD_RESET)
        return Response({"message": "Password reset code sent to your email."})


class ResetPasswordView(APIView):
    permission_classes = [AllowAny]

    @transaction.atomic
    def post(self, request):
        serializer = ResetPasswordSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        email = serializer.validated_data["email"]
        otp = serializer.validated_data["otp"]

        try:
            verify_otp(
                email=email,
                purpose=EmailOTP.Purpose.PASSWORD_RESET,
                otp_code=otp,
            )
        except OTPError as exc:
            return Response({"detail": exc.message, "code": exc.code}, status=400)

        user = get_user_model().objects.filter(email__iexact=email, is_active=True).first()
        if not user:
            return Response(
                {"detail": "No active account found with this email."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        user.set_password(serializer.validated_data["password"])
        user.save()
        return Response({"message": "Password updated successfully."})


class ResendOTPView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = ResendOTPSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        email = serializer.validated_data["email"]
        purpose = serializer.validated_data["purpose"]

        if purpose == EmailOTP.Purpose.REGISTER:
            if not PendingRegistration.objects.filter(email__iexact=email).exists():
                return Response(
                    {"detail": "No pending registration for this email."},
                    status=status.HTTP_400_BAD_REQUEST,
                )
        elif purpose == EmailOTP.Purpose.PASSWORD_RESET:
            if not get_user_model().objects.filter(
                email__iexact=email, is_active=True
            ).exists():
                return Response(
                    {"detail": "No active account found with this email."},
                    status=status.HTTP_400_BAD_REQUEST,
                )

        issue_otp(email=email, purpose=purpose)
        return Response({"message": "Verification code sent."})