from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response
from rest_framework import status
from .models import Branch, Account,AccountOpeningApplication
from .serializers import( BranchSerializer, AccountCreateSerializer,DepositRequestSerializer,
                          OTPVerifySerializer,AccountOpenStep1Serializer,AccountOpenOTPSerializer,
                          CustomerAccountListSerializer)
import logging
from rest_framework.views import APIView
from django.core.cache import cache
import uuid, random, os
from django.contrib.auth import get_user_model
from django.contrib.auth.hashers import make_password
from rest_framework.parsers import MultiPartParser, FormParser
from datetime import date
from django.db import transaction
from django.core.mail import send_mail
from django.conf import settings
from rest_framework.permissions import IsAuthenticated
from django.core.files.base import ContentFile
from django.core.files.storage import default_storage
from loan.permissions import IsAdmin,IsUserRole,IsSubAdmin,IsAdminOrSubAdmin
from authentication.models import UserProfile

NEW_ACCOUNT_CACHE_TTL = 800
NEW_ACCOUNT_CACHE_PREFIX = "account_open_otp_"

# Set up logging for error tracking
logger = logging.getLogger(__name__)
User = get_user_model()
# ----- Branch IFSC Lookup -----
@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_all_ifsc_codes(request):
    try:
        branches = Branch.objects.all()
        serializer = BranchSerializer(branches, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)

    except Exception as e:
        logger.error(f"Error fetching IFSC codes: {e}", exc_info=True)
        return Response(
            {"detail": "An internal server error occurred while retrieving IFSC codes."},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )
@api_view(['POST'])
@permission_classes([IsAdmin, IsSubAdmin])
def create_new_account(request):

    customer_id = request.data.get("customer_id")
    email = request.data.get("email")
    phone = request.data.get("mobile_number")  # <-- FIXED

    # Required fields
    if not customer_id:
        return Response({"detail": "customer_id is required."}, status=400)

    if not email:
        return Response({"detail": "email is required."}, status=400)

    if not phone:
        return Response({"detail": "mobile_number is required."}, status=400)

    # 1. Verify customer_id exists
    try:
        profile = UserProfile.objects.get(customer_id=customer_id)
    except UserProfile.DoesNotExist:
        return Response({"detail": "Invalid customer_id. Customer not found."}, status=404)

    # 2. Verify email matches
    if profile.user.email.lower() != email.lower():
        return Response({"detail": "Email does not match this customer."}, status=400)

    # 3. Verify phone matches
    if profile.phone != phone:
        return Response({"detail": "Phone number does not match this customer."}, status=400)

    # 4. Verify user is verified
    if not profile.is_verified:
        return Response({"detail": "Customer is not verified."}, status=403)

    # 5. Only normal users can have accounts
    if profile.role != "user":
        return Response({"detail": "Only regular users can have bank accounts."}, status=403)

    # 6. Create account
    serializer = AccountCreateSerializer(data=request.data)

    if serializer.is_valid():
        account = serializer.save(user=profile.user)
        return Response(AccountCreateSerializer(account).data, status=201)

    return Response(serializer.errors, status=400)

# ----- Update Account -----
@api_view(['PUT', 'PATCH'])
@permission_classes([IsAdmin,IsSubAdmin])
def update_account(request, pk):
    """
    Update an existing account by its primary key.
    PUT: Full update
    PATCH: Partial update
    """
    try:
        account = Account.objects.get(pk=pk)
    except Account.DoesNotExist:
        return Response({"detail": "Account not found."}, status=status.HTTP_404_NOT_FOUND)

    serializer = AccountCreateSerializer(account, data=request.data, partial=True)
    if serializer.is_valid():
        serializer.save()
        return Response(serializer.data)
    
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)



# ----- Get or Delete Account -----
@api_view(['GET', 'DELETE'])
@permission_classes([IsAdmin,IsSubAdmin])
def account_detail(request, pk):
    """
    GET: Retrieve account details by primary key.
    DELETE: Delete account by primary key.
    """
    try:
        account = Account.objects.get(pk=pk)
    except Account.DoesNotExist:
        return Response({"detail": "Account not found."}, status=status.HTTP_404_NOT_FOUND)

    if request.method == 'GET':
        serializer = AccountCreateSerializer(account)
        return Response(serializer.data)

    if request.method == 'DELETE':
        try:
            account.delete()
            return Response({"detail": "Account deleted successfully."}, status=status.HTTP_204_NO_CONTENT)
        except Exception as e:
            logger.error(f"Error deleting account: {e}", exc_info=True)
            return Response({"detail": "Error deleting account."}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
        

@api_view(["GET"])
@permission_classes([IsAuthenticated,IsAdminOrSubAdmin])
def list_all_customer_accounts(request):
    accounts = Account.objects.all()
    serializer = CustomerAccountListSerializer(accounts, many=True)
    return Response(serializer.data, status=200)


         # ----- Search Accounts -----
@api_view(['GET'])
@permission_classes([IsAdmin,IsSubAdmin])
def search_accounts(request):
    """
    Search accounts by account_number or mobile_number.
    Query parameters:
        - account_number
        - mobile_number
    """
    account_number = request.query_params.get('account_number', None)
    mobile_number = request.query_params.get('mobile_number', None)

    if not account_number and not mobile_number:
        return Response(
            {"detail": "Please provide 'account_number' or 'mobile_number' query parameter."},
            status=status.HTTP_400_BAD_REQUEST
        )

    accounts = Account.objects.all()

    if account_number:
        accounts = accounts.filter(account_number__iexact=account_number)
    if mobile_number:
        accounts = accounts.filter(mobile_number__iexact=mobile_number)

    if not accounts.exists():
        return Response({"detail": "No accounts found."}, status=status.HTTP_404_NOT_FOUND)

    serializer = AccountCreateSerializer(accounts, many=True)
    return Response(serializer.data)


    
class DepositRequestAPIView(APIView):
    """
    Handles the initial request for deposit, simulates payment, sends OTP.
    """
    permission_classes = [IsAuthenticated,IsUserRole]

    def post(self, request, *args, **kwargs):
        # 1. Validate the input data
        serializer = DepositRequestSerializer(
            data=request.data, 
            context={'request': request}
        )
        serializer.is_valid(raise_exception=True)
        validated_data = serializer.validated_data
        
        target_account = validated_data['target_account']
        deposit_amount = validated_data['amount']
        
        # --- 2. Simulate Payment Gateway/Bank Authorization ---
        # In a real system, a call to a payment gateway (e.g., Stripe, Razorpay) 
        # would happen here. We simulate success.
        
        # --- 3. Generate and Cache OTP ---
        otp_code = str(random.randint(100000, 999999))
        session_token = uuid.uuid4()
        
        # Store OTP and validated data for 5 minutes (300 seconds)
        cache_key = f'deposit_session_{session_token}'
        cache_data = {
            'otp': otp_code,
            'target_account_id': target_account.id,
            'amount': deposit_amount,
            'user_id': request.user.id
        }
        cache.set(cache_key, cache_data, 300) 
        
        # --- 4. Send OTP via Email ---
        try:
            send_mail(
                subject='Your Deposit Verification Code',
                message=f'Your one-time password (OTP) to confirm a deposit of {deposit_amount} is: {otp_code}. It is valid for 5 minutes.',
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[request.user.email], # Sends OTP to the logged-in user's email
                fail_silently=False,
            )
            logger.info(f"OTP {otp_code} sent to {request.user.email} for deposit.")
        except Exception as e:
            logger.error(f"Failed to send OTP email: {e}")
            # In a production system, you might delete the cache key here
            return Response({"error": "Failed to send verification email. Please try again."}, 
                            status=status.HTTP_500_INTERNAL_SERVER_ERROR)

        # --- 5. Return success and the session token for the next step (OTP verification) ---
        return Response({
            "message": "Deposit initiated. An OTP has been sent to your registered email.",
            "session_token": session_token,
            "account_email": request.user.email
        }, status=status.HTTP_202_ACCEPTED)


class DepositVerifyAPIView(APIView):
    """
    Handles the final OTP verification and completes the deposit.
    """
    permission_classes = [IsAuthenticated]

    def post(self, request, *args, **kwargs):
        serializer = OTPVerifySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        validated_data = serializer.validated_data
        
        session_token = validated_data['session_token']
        submitted_otp = validated_data['otp']
        cache_key = f'deposit_session_{session_token}'
        
        # 1. Check cache validity
        session_data = cache.get(cache_key)
        
        if not session_data or session_data['user_id'] != request.user.id:
            return Response({"error": "Invalid or expired session token. Please restart the deposit."}, 
                            status=status.HTTP_400_BAD_REQUEST)
        
        # 2. Check OTP
        if submitted_otp != session_data['otp']:
            return Response({"error": "Invalid OTP. Please check your email and try again."}, 
                            status=status.HTTP_400_BAD_REQUEST)

        # OTP is valid, perform the final deposit operation atomically
        target_account_id = session_data['target_account_id']
        deposit_amount = session_data['amount']
        
        try:
            with transaction.atomic():
                target_account = Account.objects.select_for_update().get(id=target_account_id)
                target_account.current_balance += deposit_amount
                target_account.save(update_fields=['current_balance'])

                # Optional: Create a Transaction log entry here for the 'Credit' transaction
                # (You would use your Transaction model from transfer/models.py)
                
            # 3. Clean up cache and return success
            cache.delete(cache_key) 
            return Response({
                "message": "Deposit verified and successfully credited to your account!",
                "status": "Success",
                "credited_amount": deposit_amount,
                "new_balance": target_account.current_balance
            }, status=status.HTTP_200_OK)

        except Account.DoesNotExist:
            return Response({"error": "Target account not found during final processing."}, 
                            status=status.HTTP_500_INTERNAL_SERVER_ERROR)
        except Exception as e:
            logger.error(f"Critical error during deposit finalization: {e}")
            return Response({"error": "System error during credit operation. Contact support."}, 
                            status=status.HTTP_500_INTERNAL_SERVER_ERROR)
        
class AccountOpenSubmitAPIView(APIView):
    permission_classes = [IsAuthenticated,IsUserRole]

    def post(self, request):
        serializer = AccountOpenStep1Serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        if not request.user.check_password(serializer.validated_data['current_password']):
            return Response({"current_password": ["Incorrect password."]}, status=400)

        # Save uploaded files temporarily and cache paths
        tmp_folder = "tmp_accounts"
        cache_payload = serializer.validated_data.copy()
        file_fields = ['customer_photo', 'aadhaar_front', 'aadhaar_back', 'pan_card', 'address_proof']
        for field in file_fields:
            uploaded_file = cache_payload.pop(field, None)
            if uploaded_file:
                file_path = default_storage.save(
                    os.path.join(tmp_folder, uploaded_file.name),
                    ContentFile(uploaded_file.read())
                )
                cache_payload[field] = file_path

        # Generate OTP and session token
        otp_code = str(random.randint(100000, 999999))
        session_token = str(uuid.uuid4())
        cache_payload.update({"user_id": request.user.id, "otp": otp_code})
        cache_key = NEW_ACCOUNT_CACHE_PREFIX + session_token
        cache.set(cache_key, cache_payload, NEW_ACCOUNT_CACHE_TTL)

        # Send OTP email
        send_mail(
            subject="Account Opening OTP",
            message=f"Your OTP to verify account opening is: {otp_code}. Valid for 5 minutes.",
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[request.user.email],
            fail_silently=False
        )

        return Response({
            "message": "OTP sent to your email. Proceed to OTP verification.",
            "session_token": session_token
        }, status=202)


# ---------------- Step 2: Verify OTP & Create Application ----------------
# ---------------- Step 2: Verify OTP & Create Application + REAL ACCOUNT ----------------
class AccountOpenVerifyOTPAPIView(APIView):
    permission_classes = [IsAuthenticated,IsUserRole]

    def post(self, request):
        serializer = AccountOpenOTPSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        session_token = str(serializer.validated_data['session_token'])
        otp = serializer.validated_data['otp']
        cache_key = NEW_ACCOUNT_CACHE_PREFIX + session_token
        cached = cache.get(cache_key)

        if not cached or cached.get('user_id') != request.user.id:
            return Response({"error": "Invalid or expired session token."}, status=400)
        if otp != cached['otp']:
            return Response({"otp": ["Invalid OTP."]}, status=400)

        # Prepare file fields
        file_fields = ['customer_photo', 'aadhaar_front', 'aadhaar_back', 'pan_card', 'address_proof']
        account_file_data = {}
        for field in file_fields:
            file_path = cached.get(field)
            if file_path and default_storage.exists(file_path):
                with default_storage.open(file_path, 'rb') as f:
                    account_file_data[field] = ContentFile(f.read(), name=os.path.basename(file_path))
                default_storage.delete(file_path)

        # Create Account Opening Application
        account_application = AccountOpeningApplication.objects.create(
            user=request.user,
            full_name=cached['full_name'],
            email=cached['email'],
            mobile_number=cached['mobile_number'],
            address=cached.get('address', ''),
            account_type=cached['account_type'],
            initial_deposit=cached['initial_deposit'],
            upi_pin=cached['upi_pin'], 
            **account_file_data
        )

        # ⭐⭐⭐⭐⭐⭐⭐⭐⭐⭐⭐⭐⭐⭐⭐⭐⭐⭐⭐⭐⭐⭐⭐⭐⭐⭐⭐⭐
        # ⭐ CREATE REAL ACCOUNT HERE ⭐
        # ⭐⭐⭐⭐⭐⭐⭐⭐⭐⭐⭐⭐⭐⭐⭐⭐⭐⭐⭐⭐⭐⭐⭐⭐⭐⭐⭐⭐

        # 1. choose a branch (first branch)
        branch = Branch.objects.first()
        if not branch:
            return Response({"error": "No branch exists. Add branch first."}, status=500)

        # 2. generate account number
        account_number = str(random.randint(10**9, 10**10 - 1))  # 10 digit number

        # 3. create real account
        real_account = Account.objects.create(
            user=request.user,
            account_number=account_number,
            account_type=account_application.account_type,
            

            branch=branch,
            ifsc_code=branch.ifsc_code,

            opening_balance=account_application.initial_deposit,
            current_balance=account_application.initial_deposit,

            full_name=account_application.full_name,
            customer_id=request.user.userprofile.customer_id,

            dob=date.today(),  # change if you want profile DOB
            mobile_number=account_application.mobile_number,
            address=account_application.address,
            email=account_application.email,

            # documents
            customer_photo=account_application.customer_photo,
            aadhaar_front=account_application.aadhaar_front,
            aadhaar_back=account_application.aadhaar_back,
            pan_card=account_application.pan_card,
            address_proof=account_application.address_proof,
            upi_pin=account_application.upi_pin,
            interest_rate=0,
            status="Active"
        )

        # 4. update application status
        account_application.status = "Completed"
        account_application.save()

        # ⭐ END REAL ACCOUNT CREATION ⭐

        cache.delete(cache_key)

        return Response({
            "message": "Account created successfully!",
            "application_id": account_application.id,
            "account_number": real_account.account_number
        }, status=201)
