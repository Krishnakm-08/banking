# accounts/views.py

from django.contrib.auth.models import User
from django.contrib.auth import authenticate
from django.contrib.auth.hashers import make_password
from django.utils import timezone
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework import status
from loan.permissions import IsAdmin,IsSubAdmin
from .utils import send_user_id_email

from rest_framework_simplejwt.tokens import RefreshToken

from .models import UserProfile
from .serializers import (
    SignupSerializer, VerifyOTPSerializer, ResendOTPSerializer,
    LoginSerializer, ForgotPasswordSerializer, ResetPasswordSerializer,
    ChangePasswordSerializer, ProfileSerializer,VerifyResetOTPSerializer
)

from .utils import send_otp_email, generate_jwt_tokens


# ---------------- SIGNUP -------------------
# ---------------- SIGNUP (UPDATED NO OTP FOR ADMIN/SUBADMIN) -------------------
@api_view(["POST"])
def signup(request):
    serializer = SignupSerializer(data=request.data)
    if not serializer.is_valid():
        return Response(serializer.errors, status=400)

    data = serializer.validated_data
    role = data.get("role", "user")  # default role is user

    # Determine initial active & verified status
    if role == "user":
        is_active = False
        is_verified = False   # user must verify OTP
    elif role == "subadmin":
        is_active = False     # wait for admin approval
        is_verified = False    # skip OTP
    elif role == "admin":
        is_active = True
        is_verified = True    # skip OTP
    else:
        return Response({"error": "Invalid role"}, status=400)

    # Create user
    user = User.objects.create(
        username=data["email"],
        email=data["email"],
        password=make_password(data["password"]),
        is_active=is_active,
        is_staff=True if role in ["admin", "subadmin"] else False,  # admin/subadmin get staff privileges
        is_superuser=True if role == "admin" else False
    )

    # Create profile
    profile = UserProfile.objects.create(
        user=user,
        full_name=data["full_name"],
        phone=data.get("phone", ""),
        role=role,
        is_verified=is_verified
    )

    # Generate OTP only for normal users
    if role == "user":
        otp = profile.generate_otp()
        send_otp_email(user.email, otp)
        message = "Signup successful. OTP sent to email."
    else:
        message = f"{role.capitalize()} has been approved by the Admin."

    return Response(
        {"message": message, "email": user.email, "role": role, "is_active": is_active, "is_verified": is_verified},
        status=201
    )

@api_view(["POST"])
def verify_otp(request):
    serializer = VerifyOTPSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)

    email = serializer.validated_data["email"]
    otp = serializer.validated_data["otp"]

    try:
        user = User.objects.get(email=email)
        profile = user.userprofile
    except User.DoesNotExist:
        return Response({"error": "User not found"}, status=404)

    # OTP mismatch
    if profile.otp != otp:
        return Response({"error": "Invalid OTP"}, status=400)

    # OTP expired
    if timezone.now() - profile.otp_created_at > timezone.timedelta(minutes=5):
        return Response({"error": "OTP expired"}, status=400)

    # Activate profile and user
    profile.is_verified = True
    profile.is_active = True
    profile.otp = None

    # ---------------- Generate customer_id now (for normal users only) ----------------
    if profile.role == "user" and not profile.customer_id:
        last_profile = UserProfile.objects.filter(role="user").exclude(customer_id__isnull=True).order_by('-id').first()
        if last_profile and last_profile.customer_id:
            try:
                last_number = int(last_profile.customer_id[3:])
            except ValueError:
                last_number = 0
        else:
            last_number = 0

        # Ensure no duplicates
        while True:
            new_number = last_number + 1
            new_cid = f"CUS{new_number:04d}"
            if not UserProfile.objects.filter(customer_id=new_cid).exists():
                profile.customer_id = new_cid
                break
            last_number += 1

    # Save profile and activate user
    profile.save()
    user.is_active = True
    user.save()

    # Send email with customer_id
    send_user_id_email(user.email, profile.customer_id)

    return Response({
        "message": "OTP Verified Successfully! You can now login.",
        "user_id": profile.customer_id
    }, status=200)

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
# ---------------- LOGIN (UPDATED — BLOCK SUBADMIN UNTIL APPROVED) -------------------
@api_view(["POST"])
def login(request):
    serializer = LoginSerializer(data=request.data)
    if not serializer.is_valid():
        return Response(serializer.errors, status=400)

    email = serializer.validated_data["email"]
    password = serializer.validated_data["password"]

    try:
        user_obj = User.objects.get(email=email)
    except User.DoesNotExist:
        return Response({"error": "Invalid email or password"}, status=400)

    user = authenticate(username=user_obj.username, password=password)

    if not user:
        return Response({"error": "Invalid email or password"}, status=400)

    profile = getattr(user, "userprofile", None)

    # Superuser skips checks
    if not user.is_superuser:
    # Normal users must verify email
     if profile.role == "user" and not profile.is_verified:
        return Response({"error": "Email not verified"}, status=403)

    # All non-superusers must be active
     if not user.is_active:
        return Response({"error": "Your account is not yet approved by admin"}, status=403)

    tokens = generate_jwt_tokens(user)

    return Response({
        "message": "Login successful",
        "access": str(tokens["access"]),
        "refresh": str(tokens["refresh"]),
        "role": profile.role if profile else "admin"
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
    serializer.is_valid(raise_exception=True)

    email = serializer.validated_data["email"]

    try:
        user = User.objects.get(email=email)
        profile = user.userprofile
    except User.DoesNotExist:
        return Response({"error": "User not found"}, status=404)

    # Generate OTP using existing function
    otp = profile.generate_otp()

    # Send OTP email
    send_otp_email(email, otp)

    return Response({"message": "OTP sent to your email for password reset"}, status=200)


@api_view(["POST"])
def verify_reset_otp(request):
    serializer = VerifyResetOTPSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)

    email = serializer.validated_data["email"]
    otp = serializer.validated_data["otp"]

    try:
        user = User.objects.get(email=email)
        profile = user.userprofile
    except User.DoesNotExist:
        return Response({"error": "User not found"}, status=404)

    # OTP mismatch
    if profile.otp != otp:
        return Response({"error": "Invalid OTP"}, status=400)

    # OTP expired (5 minutes)
    if timezone.now() - profile.otp_created_at > timezone.timedelta(minutes=5):
        return Response({"error": "OTP expired"}, status=400)

    # Mark OTP as verified for password reset
    profile.otp_verified_for_reset = True
    profile.otp = None  # clear the OTP
    profile.save()

    return Response({"message": "OTP verified successfully. You may now reset your password."}, status=200)

# ---------------- RESET PASSWORD -------------------
@api_view(["POST"])
def reset_password(request):
    serializer = ResetPasswordSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)

    email = serializer.validated_data["email"]
    new_password = serializer.validated_data["new_password"]

    try:
        user = User.objects.get(email=email)
        profile = user.userprofile
    except User.DoesNotExist:
        return Response({"error": "User not found"}, status=404)

    # Must verify OTP first
    if not profile.otp_verified_for_reset:
        return Response({"error": "OTP not verified"}, status=400)

    # Reset password
    user.set_password(new_password)
    user.save()

    # Clear OTP verified flag
    profile.otp_verified_for_reset = False
    profile.save()

    return Response({"message": "Password reset successfully"}, status=200)

# ---------------- CHANGE PASSWORD -------------------
@api_view(["POST"])
@permission_classes([IsAuthenticated])
def change_password(request):
    serializer = ChangePasswordSerializer(data=request.data)
    if not serializer.is_valid():
        return Response(serializer.errors, status=400)

    old_password = serializer.validated_data["old_password"]
    new_password = serializer.validated_data["new_password"]
    confirm_password = serializer.validated_data["confirm_password"]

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
@api_view(["PUT"])
@permission_classes([IsAuthenticated, IsAdmin])
def manage_subadmin(request, user_id):

    if not request.user.is_superuser:
        return Response({"error": "Only superuser can perform this action"}, status=403)

    # Fetch subadmin user
    try:
        subadmin = User.objects.get(id=user_id)
    except User.DoesNotExist:
        return Response({"error": "User not found"}, status=404)

    # Fetch profile
    try:
        profile = subadmin.userprofile
    except UserProfile.DoesNotExist:
        return Response({"error": "UserProfile not found"}, status=404)

    # Ensure this is a subadmin
    if profile.role != "subadmin":
        return Response({"error": "This user is not a subadmin"}, status=400)

    action = request.data.get("action")

    if action not in ["approve", "reject"]:
        return Response({"error": "Invalid action (use 'approve' or 'reject')"}, status=400)

    # ------------ APPROVE SUBADMIN ------------
    if action == "approve":
        subadmin.is_active = True
        subadmin.is_staff = True

        profile.subadmin_approval_status = "approved"
        profile.status = "active"     # ✔ FIXED: Now account becomes ACTIVE

        profile.save()
        subadmin.save()

        return Response({"message": "Subadmin approved successfully"})

    # ------------ REJECT SUBADMIN ------------
    if action == "reject":
        subadmin.is_active = False
        subadmin.is_staff = False

        profile.subadmin_approval_status = "rejected"
        profile.status = "inactive"   # ✔ FIXED: keep inactive when rejected

        profile.save()
        subadmin.save()

        return Response({"message": "Subadmin rejected successfully"})

# ---------------- LIST PENDING SUBADMINS -------------------
@api_view(["GET"])
@permission_classes([IsAuthenticated, IsAdmin])
def all_subadmins(request):

    subadmins = UserProfile.objects.filter(role="subadmin")

    data = [{
        "id": p.user.id,
        "name": p.full_name,
        "email": p.user.email,
        "phone": p.phone,
        "role": p.role,
        "is_verified": p.is_verified,
        "approval_status": p.subadmin_approval_status,
        "account_status": p.status
    } for p in subadmins]

    return Response(data)
