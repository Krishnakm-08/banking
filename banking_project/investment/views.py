from rest_framework import generics,status
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from .models import PrivateStock, GovernmentStock,MutualFundInvestment,DematAccount,FixedDeposit,GovernmentScheme, GovernmentInvestment,WalletTransaction,BankWallet
from .serializers import( PrivateStockSerializer, GovernmentStockSerializer,
MutualFundCreateSerializer,MutualFundSummarySerializer,    SendMobileOTPSerializer,
    VerifyMobileOTPSerializer,DematPersonalDetailsSerializer,
    DematDetailSerializer,FDCreateSerializer,FDConfirmSerializer,FDPaymentSummarySerializer,
    GovernmentSchemeSerializer, 
    GovernmentInvestmentProfileSerializer, GovernmentInvestmentSummarySerializer,
        GovernmentContributionCreateSerializer,
    VerifyUPIPaymentSerializer,SendFDOTPSerializer,VerifyFDOTPSerializer,
    PaymentSummarySerializer,MutualFundEditSerializer,GovernmentInvestmentEditSerializer,FixedDepositEditSerializer,AdminInvestmentSerializer,WalletWithdrawSerializer)
from authentication.permissions import IsAdmin ,IsUserRole
from .utils import calculate_mutual_fund_maturity,lookup_interest_rate,calc_maturity_for_scheme,generate_transaction_id,calculate_fd_maturity
from accounts.models import Account  
from django.utils import timezone
from django.core.mail import send_mail
from django.conf import settings
import random
from rest_framework.views import APIView
from django.shortcuts import get_object_or_404
from accounts.models import Branch
from decimal import Decimal
from django.db import transaction
from .serializers import SendOTPSerializer1,VerifyOTPSerializer1





OTP_EXPIRY_SECONDS = 300  # 5 minutes

MODEL_MAP = {
    "mutual_fund": MutualFundInvestment,
    "demat": DematAccount,
    "fixed_deposit": FixedDeposit,
    "government_investment": GovernmentInvestment,
    "private_stock": PrivateStock,
    "government_stock": GovernmentStock,
}


# -----------------------
#   PRIVATE STOCK CRUD
# -----------------------
class PrivateStockCreateView(generics.CreateAPIView):
    queryset = PrivateStock.objects.all()
    serializer_class = PrivateStockSerializer
    permission_classes = [IsAuthenticated, IsAdmin]

    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user)


class PrivateStockListView(generics.ListAPIView):
    queryset = PrivateStock.objects.all()
    serializer_class = PrivateStockSerializer
    permission_classes = [IsAuthenticated, IsAdmin]


# -----------------------
#   GOVERNMENT Stock CRUD
# -----------------------
class GovernmentStockCreateView(generics.CreateAPIView):
    queryset = GovernmentStock.objects.all()
    serializer_class = GovernmentStockSerializer
    permission_classes = [IsAuthenticated, IsAdmin]

    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user)


class GovernmentStockListView(generics.ListAPIView):
    queryset = GovernmentStock.objects.all()
    serializer_class = GovernmentStockSerializer
    permission_classes = [IsAuthenticated, IsAdmin]

# ______________________________MUTUAL FUND________________________________________

class MutualFundCreateView(generics.CreateAPIView):
    """
    Single endpoint: receive personal + fund details in one POST.
    Calculates expected_maturity_value and saves record.
    """
    queryset = MutualFundInvestment.objects.all()
    serializer_class = MutualFundCreateSerializer
    permission_classes = [IsAuthenticated,IsUserRole]

    def perform_create(self, serializer):
        # Calculate maturity
        data = serializer.validated_data
        inv_type = data.get("investment_type")
        amount = data.get("amount")
        expected_return = data.get("expected_return_percent")
        duration = data.get("duration_years")
        frequency = data.get("sip_frequency") or "monthly"

        maturity = calculate_mutual_fund_maturity(inv_type, amount, expected_return, duration, frequency)
        serializer.save(user=self.request.user, expected_maturity_value=maturity)

class MutualFundDetailView(generics.RetrieveAPIView):
    """
    Returns formatted summary for frontend confirm page.
    """
    queryset = MutualFundInvestment.objects.all()
    serializer_class = MutualFundSummarySerializer   # <-- changed
    permission_classes = [IsAuthenticated, IsUserRole]
    lookup_field = "id"
    lookup_url_kwarg = "investment_id"

    def get(self, request, *args, **kwargs):
        inv = self.get_object()
        if inv.user != request.user:
            return Response({"detail": "Not found."}, status=status.HTTP_404_NOT_FOUND)
        return super().get(request, *args, **kwargs)



# class SendOTPView(generics.GenericAPIView):
#     """
#     Trigger sending 4-digit OTP to the investment's email and update status -> otp_sent.
#     """
#     permission_classes = [IsAuthenticated]

#     def post(self, request, *args, **kwargs):
#         investment_id = request.data.get("investment_id")
#         try:
#             inv = MutualFundInvestment.objects.get(id=investment_id, user=request.user)
#         except MutualFundInvestment.DoesNotExist:
#             return Response({"detail": "Investment not found."}, status=status.HTTP_404_NOT_FOUND)

#         # generate 4-digit OTP
#         otp_code = f"{random.randint(1000, 9999)}"
#         inv.otp = otp_code
#         inv.otp_created_at = timezone.now()
#         inv.status = "otp_sent"
#         inv.save(update_fields=["otp", "otp_created_at", "status"])

#         # send email
#         subject = "Your OTP for Mutual Fund Investment"
#         message = f"Your OTP to confirm the investment (ID: {inv.id}) is: {otp_code}. It expires in 5 minutes."
#         from_email = settings.DEFAULT_FROM_EMAIL
#         recipient_list = [inv.email]

#         send_mail(subject, message, from_email, recipient_list, fail_silently=False)

#         return Response({"detail": "OTP sent to email."})


# class VerifyOTPView(generics.GenericAPIView):
#     """
#     Verify OTP posted by frontend. If valid, mark investment as verified.
#     """
#     serializer_class = OTPVerifySerializer
#     permission_classes = [IsAuthenticated]

#     def post(self, request, *args, **kwargs):
#         serializer = self.get_serializer(data=request.data)
#         serializer.is_valid(raise_exception=True)
#         inv_id = serializer.validated_data["investment_id"]
#         otp = serializer.validated_data["otp"]

#         try:
#             inv = MutualFundInvestment.objects.get(id=inv_id, user=request.user)
#         except MutualFundInvestment.DoesNotExist:
#             return Response({"detail": "Investment not found."}, status=status.HTTP_404_NOT_FOUND)

#         if inv.is_otp_valid(otp, expiry_seconds=OTP_EXPIRY_SECONDS):
#             inv.status = "verified"
#             # optionally: set selected_account now if frontend passed account id earlier; we leave it as-is
#             inv.save(update_fields=["status"])
#             return Response({"detail": "OTP verified. Investment completed."})
#         else:
#             return Response({"detail": "Invalid or expired OTP."}, status=status.HTTP_400_BAD_REQUEST)    


# ---------------------------------------------------
class SendDematOTPView(generics.GenericAPIView):
    serializer_class = SendMobileOTPSerializer
    permission_classes = [IsAuthenticated]

    def post(self, request):
        mobile = request.data.get("mobile_number")

        # Create record
        demat = DematAccount.objects.create(
            user=request.user,
            mobile_number=mobile,
            status="pending"
        )

        otp = str(random.randint(1000, 9999))
        demat.otp = otp
        demat.otp_created_at = timezone.now()
        demat.save()

        # Here you integrate SMS API (Twilio)
        print("OTP SENT:", otp)

        return Response({
            "detail": "OTP sent successfully.",
            "demat_id": demat.id
        })
    

class VerifyDematOTPView(generics.GenericAPIView):
    serializer_class = VerifyMobileOTPSerializer
    permission_classes = [IsAuthenticated]

    def post(self, request):
        demat_id = request.data.get("demat_id")
        otp = request.data.get("otp")

        try:
            demat = DematAccount.objects.get(id=demat_id, user=request.user)
        except:
            return Response({"detail": "Invalid Demat request."}, status=404)

        if demat.is_otp_valid(otp):
            demat.status = "verified"
            demat.save()
            return Response({"detail": "OTP verified"})
        
        return Response({"detail": "Invalid or expired OTP"}, status=400)
    

class DematPersonalDetailsView(APIView):
    """
    Accept POST to update personal + bank details for a DematAccount.
    URL: POST /api/investment/demat/details/<int:id>/
    """
    permission_classes = [IsAuthenticated]

    def post(self, request, id):
        # fetch the demat record by id
        demat = get_object_or_404(DematAccount, id=id)

        # ensure the record belongs to the requesting user
        if demat.user != request.user:
            return Response({"detail": "Not found."}, status=status.HTTP_404_NOT_FOUND)

        data = request.data.copy()

        # If 'ifsc' provided as an IFSC code string, try to resolve to Branch id
        # (Your serializer expects a Branch id; accept either id or code for convenience)
        if "ifsc" in data and data["ifsc"] is not None:
            # allow client to send either numeric branch id or ifsc_code string
            if isinstance(data["ifsc"], str) and not data["ifsc"].isdigit():
                branch = Branch.objects.filter(ifsc_code=data["ifsc"].strip()).first()
                if not branch:
                    return Response({"ifsc": "Invalid IFSC code"}, status=status.HTTP_400_BAD_REQUEST)
                data["ifsc"] = branch.id

        # Partial update (don't require all fields)
        serializer = DematPersonalDetailsSerializer(demat, data=data, partial=True)
        if serializer.is_valid():
            serializer.save()
            return Response({
                "message": "Personal details updated successfully",
                "data": serializer.data
            }, status=status.HTTP_200_OK)

        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)



class DematReviewView(generics.RetrieveAPIView):
    serializer_class = DematDetailSerializer
    queryset = DematAccount.objects.all()
    permission_classes = [IsAuthenticated]
    lookup_field = "id"

    def get(self, request, *args, **kwargs):
        obj = self.get_object()
        if obj.user != request.user:
            return Response({"detail": "Not found"}, status=404)

        # Mask details
        masked = {
            "full_name": obj.full_name,
            "email": "*******@" + obj.email.split("@")[1],
            "mobile_number": "+91 XXXXX" + obj.mobile_number[-4:],
            "pan_number": "xxx xxxx " + obj.pan_number[-4:],
            "address": obj.address,
            "bank_account_number": "xxxxxx" + obj.bank_account_number[-4:],
            "ifsc_code": obj.ifsc.ifsc_code if obj.ifsc else None,
            "account_type": obj.account_type,
        }

        return Response(masked)
    
class CreateDematAccountView(generics.GenericAPIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, demat_id):
        try:
            demat = DematAccount.objects.get(id=demat_id, user=request.user)
        except:
            return Response({"detail": "Invalid request"}, 404)

        demat.generate_demat_id()
        demat.status = "active"
        demat.save()

        return Response({
            "detail": "Demat Account Created Successfully",
            "demat_id": demat.demat_id,
            "bank_name": "Your Bank",   # You can integrate API
            "status": "active"
        })
    


class FDCreateView(generics.CreateAPIView):
    serializer_class = FDCreateSerializer
    permission_classes = [IsAuthenticated]

    def perform_create(self, serializer):
        # create FD with pending status
        fd = serializer.save()
        # lookup interest rate and maturity now and save
        rate = lookup_interest_rate(fd.tenure_years, fd.interest_payout)
        maturity = calculate_fd_maturity(fd.amount, rate, fd.tenure_years, fd.interest_payout)
        fd.interest_rate = rate
        fd.maturity_amount = maturity
        fd.save(update_fields=["interest_rate", "maturity_amount"])
        # return object is accessible via serializer.instance in DRF default.

class FDConfirmView(generics.RetrieveAPIView):
    queryset = FixedDeposit.objects.all()
    serializer_class = FDConfirmSerializer
    permission_classes = [IsAuthenticated]
    lookup_field = "id"
    def get(self, request, *args, **kwargs):
        fd = self.get_object()
        if fd.user != request.user:
            return Response({"detail": "Not found."}, status=status.HTTP_404_NOT_FOUND)
        serializer = self.get_serializer(fd)
        return Response(serializer.data)

class FDSendOTPView(generics.GenericAPIView):
    serializer_class = SendFDOTPSerializer
    permission_classes = [IsAuthenticated]

    def post(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        fd_id = serializer.validated_data["fd_id"]
        try:
            fd = FixedDeposit.objects.get(id=fd_id, user=request.user)
        except FixedDeposit.DoesNotExist:
            return Response({"detail": "FD not found."}, status=status.HTTP_404_NOT_FOUND)

        # check account balance before sending OTP (optional)
        acc = fd.selected_account
        if acc.current_balance < fd.amount:
            return Response({"detail": "Insufficient balance in selected account."}, status=status.HTTP_400_BAD_REQUEST)

        otp_code = f"{random.randint(1000, 9999)}"
        fd.otp = otp_code
        fd.otp_created_at = timezone.now()
        fd.status = "otp_sent"
        fd.save(update_fields=["otp", "otp_created_at", "status"])

        # TODO: Integrate SMS provider here — currently we print for dev
        print("FD OTP SENT:", otp_code)

        return Response({"detail": "OTP sent to registered mobile number."})

class FDVerifyOTPView(generics.GenericAPIView):
    serializer_class = VerifyFDOTPSerializer
    permission_classes = [IsAuthenticated]

    def post(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        fd_id = serializer.validated_data["fd_id"]
        otp = serializer.validated_data["otp"]

        try:
            fd = FixedDeposit.objects.get(id=fd_id, user=request.user)
        except FixedDeposit.DoesNotExist:
            return Response({"detail": "FD not found."}, status=status.HTTP_404_NOT_FOUND)

        if not fd.is_otp_valid(otp, expiry_seconds=OTP_EXPIRY_SECONDS):
            return Response({"detail": "Invalid or expired OTP."}, status=status.HTTP_400_BAD_REQUEST)

        # Activate FD and debit account atomically
        acc = fd.selected_account
        if acc.current_balance < fd.amount:
            return Response({"detail": "Insufficient balance."}, status=status.HTTP_400_BAD_REQUEST)

        with transaction.atomic():
            # debit account
            acc.current_balance = (acc.current_balance - fd.amount).quantize(Decimal("0.01"))
            acc.save(update_fields=["current_balance"])

            # mark FD active
            fd.status = "active"
            fd.otp = None
            fd.otp_created_at = None
            fd.save(update_fields=["status", "otp", "otp_created_at"])

            # Optionally create ledger/transaction record in accounts app (if available)
            # e.g., AccountTransaction.objects.create(...)

        return Response({"detail": "OTP verified. Fixed Deposit created successfully."})

class FDPaymentSummaryView(generics.RetrieveAPIView):
    queryset = FixedDeposit.objects.all()
    serializer_class = FDPaymentSummarySerializer
    permission_classes = [IsAuthenticated]
    lookup_field = "id"

    def get(self, request, *args, **kwargs):
        fd = self.get_object()
        if fd.user != request.user:
            return Response({"detail": "Not found."}, status=status.HTTP_404_NOT_FOUND)
        serializer = self.get_serializer(fd)
        return Response(serializer.data)
    


    # _______________________GOVERNMENT BONDS__________________________________________

class GovernmentSchemeListView(generics.ListAPIView):
    queryset = GovernmentScheme.objects.all()
    serializer_class = GovernmentSchemeSerializer
    permission_classes = [IsAuthenticated]  # or AllowAny for public listing

class GovernmentSchemeDetailView(generics.RetrieveAPIView):
    queryset = GovernmentScheme.objects.all()
    serializer_class = GovernmentSchemeSerializer
    lookup_field = "id"
    permission_classes = [IsAuthenticated]

class GovernmentInvestmentProfileCreateView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = GovernmentInvestmentProfileSerializer(data=request.data, context={"request": request})
        if serializer.is_valid():
            investment = serializer.save()
            return Response({
                "status": True,
                "message": "Investment profile created. OTP required.",
                "investment_id": investment.id
            }, status=201)
        return Response(serializer.errors, status=400)

class GovernmentInvestmentDetailView(generics.RetrieveAPIView):
    queryset = GovernmentInvestment.objects.all()
    serializer_class = GovernmentInvestmentSummarySerializer
    permission_classes = [IsAuthenticated]
    lookup_field = "id"

    def get(self, request, *args, **kwargs):
        inv = self.get_object()
        if inv.user != request.user:
            return Response({"detail": "Not found."}, status=status.HTTP_404_NOT_FOUND)
        return super().get(request, *args, **kwargs)


# # OTP endpoints
# class SendGovOTPView(generics.GenericAPIView):
#     permission_classes = [IsAuthenticated]

#     def post(self, request, *args, **kwargs):
#         inv_id = request.data.get("investment_id")
#         inv = get_object_or_404(GovernmentInvestment, id=inv_id, user=request.user)
#         otp_code = f"{random.randint(1000, 9999)}"
#         inv.otp = otp_code
#         inv.otp_created_at = timezone.now()
#         inv.status = "otp_sent"
#         inv.save(update_fields=["otp", "otp_created_at", "status"])
#         # TODO: integrate SMS provider; for now print/log
#         print("GOV OTP SENT:", otp_code)
#         return Response({"detail": "OTP sent to registered mobile number."})

# class VerifyGovOTPView(generics.GenericAPIView):
#     permission_classes = [IsAuthenticated]

#     def post(self, request, *args, **kwargs):
#         inv_id = request.data.get("investment_id")
#         otp = request.data.get("otp")
#         inv = get_object_or_404(GovernmentInvestment, id=inv_id, user=request.user)
#         if inv.is_otp_valid(otp, expiry_seconds=OTP_EXPIRY_SECONDS):
#             inv.status = "verified"
#             inv.otp = None
#             inv.otp_created_at = None
#             inv.save(update_fields=["status", "otp", "otp_created_at"])
#             # Optionally: generate scheme-specific account id if needed (PPF account number)
#             return Response({"detail": "OTP verified. Investment activated."})
#         return Response({"detail": "Invalid or expired OTP."}, status=status.HTTP_400_BAD_REQUEST)




class GovernmentContributionCreateView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, *args, **kwargs):
        serializer = GovernmentContributionCreateSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        inv = serializer.validated_data["investment_id"]
        contribution_amount = serializer.validated_data["contribution_amount"]
        deposit_mode = serializer.validated_data["deposit_mode"]
        deposit_date = serializer.validated_data.get("deposit_date", None)
        auto_debit_enabled = serializer.validated_data.get("auto_debit_enabled", False)
        investment_type = serializer.validated_data.get("investment_type", "self")

        # set fields and mark payment pending
        inv.contribution_amount = contribution_amount
        inv.deposit_mode = deposit_mode
        inv.deposit_date = deposit_date
        inv.auto_debit_enabled = auto_debit_enabled
        inv.investment_type = investment_type
        inv.payment_status = "payment_pending"
        inv.save(update_fields=[
            "contribution_amount", "deposit_mode", "deposit_date",
            "auto_debit_enabled", "investment_type", "payment_status", "updated_at"
        ])

        return Response({
            "detail": "Contribution recorded. Proceed to payment (UPI / card).",
            "investment_id": inv.id,
            "payment_status": inv.payment_status
        }, status=status.HTTP_200_OK)

class VerifyGovUPIView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, *args, **kwargs):
        serializer = VerifyUPIPaymentSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        inv = serializer.validated_data["investment_id"]
        upi_pin = serializer.validated_data["upi_pin"]

        # Ownership check
        if inv.user != request.user:
            return Response({"detail": "Not found."}, status=status.HTTP_404_NOT_FOUND)

        # investment must be in payment_pending state or verified
        if inv.payment_status == "paid":
            return Response({"detail": "Payment already completed."}, status=status.HTTP_400_BAD_REQUEST)

        # Validate UPI PIN length/numeric already done in serializer.
        # Here: mock acceptance for any 6-digit PIN
        # If you want a stricter logic, replace this block
        if not (upi_pin.isdigit() and len(upi_pin) == 6):
            return Response({"detail": "Invalid UPI PIN."}, status=status.HTTP_400_BAD_REQUEST)

        # Process payment (mock)
        txn_id = generate_transaction_id()
        now = timezone.now()
        payment_amount = inv.contribution_amount or Decimal("0.00")

        inv.transaction_id = txn_id
        inv.payment_date = now
        inv.payment_amount = payment_amount
        inv.payment_status = "paid"
        # mark investment active
        inv.status = "active"
        inv.save(update_fields=[
            "transaction_id", "payment_date", "payment_amount", "payment_status", "status", "updated_at"
        ])

        # Update expected maturity fields using your calc utility (if scheme provides defaults)
        try:
            scheme_defaults = {
                "default_interest_rate": inv.scheme.default_interest_rate,
                "default_maturity_years": inv.scheme.default_maturity_years
            }
            calc = calc_maturity_for_scheme(
                scheme_key=inv.scheme.key,
                contribution_amount=payment_amount,
                contribution_freq=inv.contribution_frequency or "yearly",
                duration_years=inv.duration_years or inv.scheme.default_maturity_years or 0,
                chosen_interest=inv.chosen_interest_percent,
                scheme_defaults=scheme_defaults
            )
            inv.expected_maturity_value = calc["expected_maturity_value"]
            inv.expected_total_contribution = calc["total_contribution"]
            inv.maturity_date = calc["maturity_date"]
            inv.save(update_fields=["expected_maturity_value", "expected_total_contribution", "maturity_date"])
        except Exception as e:
            # don't block payment if calculation fails, but log it
            print("Maturity calc failed:", str(e))

        return Response({
            "detail": "Payment successful",
            "transaction_id": txn_id,
            "payment_amount": str(payment_amount),
            "payment_date": now,
            "status": inv.status
        }, status=status.HTTP_200_OK)

class GovernmentPaymentSummaryView(generics.RetrieveAPIView):
    permission_classes = [IsAuthenticated]
    queryset = GovernmentInvestment.objects.all()
    serializer_class = PaymentSummarySerializer
    lookup_field = "id"

    def get(self, request, *args, **kwargs):
        inv = self.get_object()
        if inv.user != request.user:
            return Response({"detail": "Not found."}, status=status.HTTP_404_NOT_FOUND)
        return super().get(request, *args, **kwargs)
    
class AllInvestmentsView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        inv_type = request.GET.get("type", "all")
        user = request.user
        results = []

        # 1️⃣ MUTUAL FUNDS
        if inv_type in ["all", "mutual"]:
            mutuals = MutualFundInvestment.objects.filter(user=user)
            for m in mutuals:
                results.append({
                    "id": m.id,   # <-- FIX ADDED
                    "type": "mutual_fund",
                    "start_date": m.sip_start_date or m.created_at.date(),
                    "amount_invested": str(m.amount),
                    "interest_rate": str(m.expected_return_percent) if m.expected_return_percent else None,
                    "maturity": str(m.expected_maturity_value) if m.expected_maturity_value else None,
                })

        # 2️⃣ FIXED DEPOSITS
        if inv_type in ["all", "fixed"]:
            fds = FixedDeposit.objects.filter(user=user)
            for f in fds:
                results.append({
                    "id": f.id,   # <-- FIX ADDED
                    "type": "fixed_deposit",
                    "start_date": f.created_at.date(),
                    "amount_invested": str(f.amount),
                    "interest_rate": str(f.interest_rate) if f.interest_rate else None,
                    "maturity": str(f.maturity_amount) if f.maturity_amount else None,
                })

        # 3️⃣ GOVERNMENT INVESTMENTS
        if inv_type in ["all", "government"]:
            govs = GovernmentInvestment.objects.filter(user=user)
            for g in govs:
                interest = g.chosen_interest_percent or g.scheme.default_interest_rate
                results.append({
                    "id": g.id,  # <-- FIX ADDED
                    "type": g.scheme.key,
                    "start_date": g.deposit_date or g.created_at.date(),
                    "amount_invested": str(g.contribution_amount),
                    "interest_rate": str(interest) if interest else None,
                    "maturity": str(g.maturity_date) if g.maturity_date else None,
                })

        return Response(results)

 
class EditInvestmentView(APIView):
 permission_classes = [IsAuthenticated]

 def patch(self, request, investment_type, investment_id):
    user = request.user

    if investment_type == "mutual":
        try:
            investment = MutualFundInvestment.objects.get(id=investment_id, user=user)
        except MutualFundInvestment.DoesNotExist:
            return Response({"error": "Investment not found"}, status=status.HTTP_404_NOT_FOUND)
        serializer = MutualFundEditSerializer(investment, data=request.data, partial=True)

    elif investment_type == "fixed":
        try:
            investment = FixedDeposit.objects.get(id=investment_id, user=user)
        except FixedDeposit.DoesNotExist:
            return Response({"error": "Investment not found"}, status=status.HTTP_404_NOT_FOUND)
        serializer = FixedDepositEditSerializer(investment, data=request.data, partial=True)

    elif investment_type == "government":
        try:
            investment = GovernmentInvestment.objects.get(id=investment_id, user=user)
        except GovernmentInvestment.DoesNotExist:
            return Response({"error": "Investment not found"}, status=status.HTTP_404_NOT_FOUND)
        serializer = GovernmentInvestmentEditSerializer(investment, data=request.data, partial=True)

    else:
        return Response({"error": "Invalid investment type"}, status=status.HTTP_400_BAD_REQUEST)

    if serializer.is_valid():
        serializer.save()
        return Response(serializer.data)
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
 

 from rest_framework import serializers



class SendOTPView1(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = SendOTPSerializer1(data=request.data)
        serializer.is_valid(raise_exception=True)

        model_name = serializer.validated_data["model_name"]
        obj_id = serializer.validated_data["id"]

        ModelClass = MODEL_MAP.get(model_name)
        if not ModelClass:
            return Response({"error": "Invalid model"}, status=400)

        try:
            obj = ModelClass.objects.get(id=obj_id, user=request.user)
        except ModelClass.DoesNotExist:
            return Response({"error": "Record not found"}, status=404)

        if not getattr(obj, "mobile_number", None):
            return Response({"error": "Mobile number not available"}, status=400)

        # Generate OTP
        otp = str(random.randint(1000, 9999))
        obj.otp = otp
        obj.otp_created_at = timezone.now()
        obj.status = "otp_sent"
        obj.save(update_fields=["otp", "otp_created_at", "status"])

        # Send OTP (print for dev)
        mobile_number = obj.mobile_number
        print(f"OTP {otp} sent to {mobile_number}")
        # TODO: integrate SMS provider here

        return Response({"message": "OTP sent successfully"})


class VerifyOTPView1(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = VerifyOTPSerializer1(data=request.data)
        serializer.is_valid(raise_exception=True)

        model_name = serializer.validated_data["model_name"]
        obj_id = serializer.validated_data["id"]
        otp = serializer.validated_data["otp"]

        ModelClass = MODEL_MAP.get(model_name)
        if not ModelClass:
            return Response({"error": "Invalid model"}, status=400)

        try:
            obj = ModelClass.objects.get(id=obj_id, user=request.user)
        except ModelClass.DoesNotExist:
            return Response({"error": "Record not found"}, status=404)

        if not obj.is_otp_valid(otp):
            return Response({"error": "Invalid or expired OTP"}, status=400)

        obj.status = "verified"
        obj.otp = None
        obj.otp_created_at = None
        obj.save(update_fields=["status", "otp", "otp_created_at"])

        return Response({"message": "OTP verified successfully"})
    

def mask_account_number(acc_no):
    if not acc_no:
        return None
    return f"XXX XXX {acc_no[-4:]}"


def mask_acc_no(number):
    if not number:
        return None
    return f"XXX XXX {number[-4:]}"


class AdminInvestmentListView(APIView):
    permission_classes = [IsAuthenticated, IsAdmin]

    def get(self, request):
        final_list = []

        # ---------------------- MUTUAL FUNDS ----------------------
        for mf in MutualFundInvestment.objects.all():
            final_list.append({
                "investment_id": f"MF-{mf.id}",
                "account_no": mask_acc_no(mf.selected_account.account_number if mf.selected_account else None),
                "plan_type": "Mutual Fund",
                "invested_amount": mf.amount,
                "status": mf.status,
            })

        # ---------------------- GOVERNMENT SCHEMES (Gov Bonds) ----------------------
        for gi in GovernmentInvestment.objects.select_related("scheme", "selected_account"):
            final_list.append({
                "investment_id": f"GOV-{gi.id}",

                "account_no": mask_acc_no(
                    gi.selected_account.account_number if gi.selected_account else None
                ),

                # Plan type = Scheme display name (Example: Public Provident Fund)
                "plan_type": gi.scheme.name,

                # invested amount: payment_amount first → fallback to contribution_amount
                "invested_amount": gi.payment_amount or gi.contribution_amount,

                # status from payment_status
                "status": gi.payment_status,
            })

        # ---------------------- FIXED DEPOSIT ----------------------
        for fd in FixedDeposit.objects.select_related("selected_account"):
            final_list.append({
                "investment_id": fd.fd_reference,
                "account_no": mask_acc_no(fd.selected_account.account_number if fd.selected_account else None),
                "plan_type": "Fixed Deposit",
                "invested_amount": fd.amount,
                "status": fd.status,
            })

        serializer = AdminInvestmentSerializer(final_list, many=True)

        return Response({
            "status": True,
            "count": len(final_list),
            "investments": serializer.data
        })
    


class WalletToAccountWithdrawView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = WalletWithdrawSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)

        amount = serializer.validated_data['amount']
        account_id = serializer.validated_data['account_id']
        upi_pin = serializer.validated_data['upi_pin']

        user = request.user

        wallet = BankWallet.objects.get(user=user)
        account = Account.objects.get(id=account_id, user=user)

        # Check UPI PIN
        if user.upi_pin != upi_pin:
            return Response({"status": False, "message": "Invalid UPI PIN"}, status=400)

        # Deduct from wallet
        wallet.balance -= Decimal(amount)
        wallet.save()

        # Add to bank account
        account.balance += Decimal(amount)
        account.save()

        # Create transaction log
        txn = WalletTransaction.objects.create(
            user=user,
            wallet=wallet,
            account=account,
            amount=amount,
            upi_pin=upi_pin,
            transaction_type="wallet_to_account"
        )

        return Response({
            "status": True,
            "message": "Amount transferred from Wallet to Bank Account",
            "transaction_id": str(txn.id),
            "amount": str(amount),
            "wallet_balance_after": str(wallet.balance),
            "account_balance_after": str(account.balance)
        })