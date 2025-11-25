# accounts/views.py

from django.contrib.auth.models import User
from django.contrib.auth import authenticate
from django.contrib.auth.hashers import make_password
from django.utils import timezone
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework import status

from rest_framework_simplejwt.tokens import RefreshToken

from .models import UserProfile
from .serializers import (
    SignupSerializer, VerifyOTPSerializer, ResendOTPSerializer,
    LoginSerializer, ForgotPasswordSerializer, ResetPasswordSerializer,
    ChangePasswordSerializer, ProfileSerializer
)

from .utils import send_otp_email, generate_jwt_tokens


# ---------------- SIGNUP -------------------
@api_view(["POST"])
def signup(request):
    serializer = SignupSerializer(data=request.data)
    if not serializer.is_valid():
        return Response(serializer.errors, status=400)

    data = serializer.validated_data

    user = User.objects.create(
        username=data["email"],
        email=data["email"],
        password=make_password(data["password"])
    )

    profile = UserProfile(
    user=user,
    full_name=data["full_name"],
    phone=data.get("phone", "")
    )
    profile.save()  # This will automatically generate customer_id


    otp = profile.generate_otp()
    send_otp_email(user.email, otp)

    return Response({"message": "Signup successful. OTP sent to email."}, status=201)


# ---------------- VERIFY OTP -------------------
@api_view(["POST"])
def verify_otp(request):
    serializer = VerifyOTPSerializer(data=request.data)
    if not serializer.is_valid():
        return Response(serializer.errors, status=400)

    email = serializer.validated_data["email"]
    otp = serializer.validated_data["otp"]

    try:
        user = User.objects.get(email=email)
        profile = user.userprofile
    except:
        return Response({"error": "User not found"}, status=404)

    if profile.otp != otp:
        return Response({"error": "Invalid OTP"}, status=400)

    if timezone.now() - profile.otp_created_at > timezone.timedelta(minutes=5):
        return Response({"error": "OTP expired"}, status=400)

    profile.is_verified = True
    profile.otp = None
    profile.save()

    return Response({"message": "OTP Verified Successfully!"}, status=200)


# ---------------- RESEND OTP -------------------
@api_view(["POST"])
def resend_otp(request):
    serializer = ResendOTPSerializer(data=request.data)
    if not serializer.is_valid():
        return Response(serializer.errors, status=400)

    email = serializer.validated_data["email"]

    try:
        user = User.objects.get(email=email)
        profile = user.userprofile
    except:
        return Response({"error": "User not found"}, status=404)

    otp = profile.generate_otp()
    send_otp_email(email, otp)

    return Response({"message": "OTP resent successfully"}, status=200)


# ---------------- LOGIN (UPDATED) -------------------
@api_view(["POST"])
def login(request):
    serializer = LoginSerializer(data=request.data)
    if not serializer.is_valid():
        return Response(serializer.errors, status=400)

    email = serializer.validated_data["email"]
    password = serializer.validated_data["password"]

    # Try to find user by email
    try:
        user_obj = User.objects.get(email=email)
    except User.DoesNotExist:
        return Response({"error": "Invalid email or password"}, status=400)

    # Authenticate using Django username
    user = authenticate(username=user_obj.username, password=password)

    if not user:
        return Response({"error": "Invalid email or password"}, status=400)

    # Skip verification for admin/superuser
    if not user.is_superuser:
        profile = getattr(user, "userprofile", None)
        if not profile or not profile.is_verified:
            return Response({"error": "Email not verified"}, status=403)

    tokens = generate_jwt_tokens(user)

    return Response({
        "message": "Login successful",
        "access": str(tokens["access"]),
        "refresh": str(tokens["refresh"]),
        "role": user.userprofile.role if hasattr(user, "userprofile") else "admin"
    })


# ---------------- LOGOUT -------------------
@api_view(["POST"])
@permission_classes([IsAuthenticated])
def logout(request):
    try:
        refresh_token = request.data["refresh"]
        token = RefreshToken(refresh_token)
        token.blacklist()
    except:
        return Response({"error": "Invalid refresh token"}, status=400)

    return Response({"message": "Logout successful"})


# ---------------- FORGOT PASSWORD -------------------
@api_view(["POST"])
def forgot_password(request):
    serializer = ForgotPasswordSerializer(data=request.data)
    if not serializer.is_valid():
        return Response(serializer.errors, status=400)

    email = serializer.validated_data["email"]

    try:
        user = User.objects.get(email=email)
        profile = user.userprofile
    except:
        return Response({"error": "User not found"}, status=404)

    otp = profile.generate_otp()
    send_otp_email(email, otp)

    return Response({"message": "OTP sent for password reset"}, status=200)


# ---------------- RESET PASSWORD -------------------
@api_view(["POST"])
def reset_password(request):
    serializer = ResetPasswordSerializer(data=request.data)
    if not serializer.is_valid():
        return Response(serializer.errors, status=400)

    email = serializer.validated_data["email"]
    otp = serializer.validated_data["otp"]
    new_password = serializer.validated_data["new_password"]

    try:
        user = User.objects.get(email=email)
        profile = user.userprofile
    except:
        return Response({"error": "User not found"}, status=404)

    if profile.otp != otp:
        return Response({"error": "Invalid OTP"}, status=400)

    user.password = make_password(new_password)
    user.save()

    profile.otp = None
    profile.save()

    return Response({"message": "Password reset successful"})


# ---------------- CHANGE PASSWORD -------------------
@api_view(["POST"])
@permission_classes([IsAuthenticated])
def change_password(request):
    serializer = ChangePasswordSerializer(data=request.data)
    if not serializer.is_valid():
        return Response(serializer.errors, status=400)

    old_password = serializer.validated_data["old_password"]
    new_password = serializer.validated_data["new_password"]

    user = request.user

    if not user.check_password(old_password):
        return Response({"error": "Old password incorrect"}, status=400)

    user.password = make_password(new_password)
    user.save()

    return Response({"message": "Password changed successfully"})


# ---------------- ME (ADMIN SAFE) -------------------
@api_view(["GET"])
@permission_classes([IsAuthenticated])
def me(request):
    user = request.user

    if user.is_superuser:
        return Response({
            "name": "Admin",
            "email": user.email,
            "role": "admin"
        })

    profile = user.userprofile

    return Response({
        "name": profile.full_name,
        "email": user.email,
        "role": profile.role
    })


# ---------------- PROFILE UPDATE -------------------
@api_view(["GET", "PUT"])
@permission_classes([IsAuthenticated])
def profile(request):

    if request.user.is_superuser:
        return Response({"error": "Admin profile cannot be edited"}, status=403)

    profile = request.user.userprofile

    if request.method == "GET":
        serializer = ProfileSerializer(profile)
        return Response(serializer.data)

    if request.method == "PUT":
        serializer = ProfileSerializer(profile, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()
            return Response({
                "message": "Profile updated successfully",
                "data": serializer.data
            })
        return Response(serializer.errors, status=400)
