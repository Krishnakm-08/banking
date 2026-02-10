# transfer/views.py

from django.db import transaction
from rest_framework import status,permissions
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework.views import APIView
# IMPORTANT: Adjust this import path if your Account model is elsewhere (e.g., from accounts.models import Account)
from accounts.models import Account
from .serializers import FundTransferSerializer ,TransactionListSerializer
from .filters import TransactionFilter
from loan.permissions import IsAdmin  
from .models import Transaction
from rest_framework.generics import GenericAPIView
from rest_framework import filters as drf_filters
from django.utils import timezone
from django.db.models import Count
from django.db.models.functions import Cast
from django.db.models import CharField, Q
from loan.permissions import IsAdmin,IsUserRole,IsSubAdmin
from loan.models import LoanApplication
from datetime import datetime, timedelta
from django.db.models import Sum, Value,DecimalField
from django.db.models.functions import Coalesce
from django.contrib.auth import get_user_model
from django.utils.timezone import now, timedelta



User = get_user_model()


class FundTransferAPIView(APIView):
    """
    Handles the execution of a fund transfer from the user's account to a payee.
    """
    permission_classes = [IsAuthenticated,IsUserRole]

    def post(self, request, *args, **kwargs):
        # 1. Validate Input Data
        serializer = FundTransferSerializer(
            data=request.data, 
            context={'request': request} 
        )
        serializer.is_valid(raise_exception=True)
        validated_data = serializer.validated_data

        source_account = validated_data['source_account']

        # --------------here is to set the upi pin validation
#        if not source_account.upi_pin:
#           raise serializers.ValidationError(
#                {"upi_pin": "This account does not have a UPI PIN set. Please contact support."}
#            )

#       if source_account.upi_pin != validated_data['upi_pin']:
#           raise serializers.ValidationError(
#               {"upi_pin": "Incorrect UPI PIN."}
#        )
                                                                     
        payee_acc_number = validated_data['payee_account_number']
        payee_ifsc = validated_data['payee_ifsc_code']
        transfer_amount = validated_data['amount']
        
        # 2. Execute Transaction
        try:
            # Use atomic transaction to ensure data integrity
            with transaction.atomic():
                # --- DEBIT (FROM) ---
                source_account.current_balance -= transfer_amount
                source_account.save(update_fields=['current_balance'])
                
                # --- CREDIT (TO) ---
                # Attempt to find payee account internally
                try:
                    payee_account = Account.objects.get(
                        account_number=payee_acc_number,
                        ifsc_code=payee_ifsc 
                    )
                    payee_account.current_balance += transfer_amount
                    payee_account.save(update_fields=['current_balance'])
                    transaction_status = "Successful (Internal)"

                except Account.DoesNotExist:
                    # External transfer initiation
                    transaction_status = "Successful (External Transfer Initiated)"
                
                # 3. Success Response
                return Response({
                    "message": "Fund transfer completed successfully.",
                    "status": transaction_status,
                    "transaction_details": {
                        "from_account": source_account.account_number,
                        "to_account": payee_acc_number,
                        "amount": transfer_amount,
                        "new_balance": source_account.current_balance
                    }
                }, status=status.HTTP_200_OK)

        except Exception as e:
            # Handles database errors or unexpected issues
            return Response({
                "error": "Transaction failed due to a system error. Funds were not deducted.",
                "details": str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
        

        # _________________REPORTS AND ANALYTICS______________________________________



# class TransactionSummaryView(APIView):
#     """
#     Return overall transaction summary (separate from filtered table).
#     - total_transactions
#     - today_transactions
#     - yesterday_transactions
#     - growth_percentage (today vs yesterday)
#     """
#     permission_classes = [ IsAdmin]

#     def get(self, request):
#         now = timezone.now()
#         # start of today and yesterday boundaries (use UTC-aware datetimes depending on your settings)
#         today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
#         yesterday_start = (today_start - timezone.timedelta(days=1))
#         yesterday_end = today_start - timezone.timedelta(microseconds=1)

#         total_transactions = Transaction.objects.count()
#         today_transactions = Transaction.objects.filter(timestamp__gte=today_start).count()
#         yesterday_transactions = Transaction.objects.filter(timestamp__gte=yesterday_start, timestamp__lte=yesterday_end).count()

#         # growth calculation: if yesterday==0 and today>0 -> 100% or null - handle gracefully
#         if yesterday_transactions == 0:
#             growth_percentage = None
#         else:
#             growth_percentage = round(((today_transactions - yesterday_transactions) / yesterday_transactions) * 100, 2)

#         return Response({
#             "total_transactions": total_transactions,
#             "today_transactions": today_transactions,
#             "yesterday_transactions": yesterday_transactions,
#             "growth_percentage": growth_percentage
#         }, status=status.HTTP_200_OK)


class TransactionListView(GenericAPIView):
    """
    Return list of transactions (table) with filters & search matching your UI:
    Filters supported via query params:
      - start_date (ISO datetime)
      - end_date
      - status (Success/Failed/Pending)
      - transaction_type (Credit/Debit)
      - reference_id (partial match)
      - account_number (matches source or payee)
      - amount (partial match)
    Also provide a general 'search' param which will search reference_id, amounts, source/payee account numbers.
    """
    permission_classes = [IsAdmin,IsSubAdmin]
    serializer_class = TransactionListSerializer
    queryset = Transaction.objects.select_related('source_account').all()
    filterset_class = TransactionFilter
    filter_backends = [drf_filters.SearchFilter,]
    # we'll implement custom search handling in get()
    search_fields = []

    def get(self, request, *args, **kwargs):
        qs = self.filter_queryset(self.get_queryset())

        # handle top-level "search" param (search bar)
        search = request.query_params.get('search', None)
        if search:
            s = search.strip()
            # annotate amount as text for search, then filter any of these
            qs = qs.annotate(amount_text=Cast('amount', CharField())).filter(
                Q(reference_id__icontains=s) |
                Q(amount_text__icontains=s) |
                Q(source_account__account_number__icontains=s) |
                Q(payee_account_number__icontains=s)
            )

        # ordering - default latest first (model Meta ordering covers it, but ensure)
        qs = qs.order_by('-timestamp')

        serializer = self.get_serializer(qs, many=True)
        return Response({
            "count": qs.count(),
            "results": serializer.data
        }, status=status.HTTP_200_OK)


class DashboardSummaryView(APIView):
    permission_classes = [IsAdmin]

    def get(self, request):

        # ---------- DATE CALCULATIONS ----------
        today = now().date()
        today_start = now().replace(hour=0, minute=0, second=0, microsecond=0)

        yesterday = today - timedelta(days=1)
        yesterday_start = today_start - timedelta(days=1)
        yesterday_end = today_start - timedelta(microseconds=1)

        # ---------- HELPER ----------
        ZERO_DECIMAL = Value(0, output_field=DecimalField())

        # ---------- TOTAL REVENUE (All Credits) ----------
        total_revenue = Transaction.objects.filter(
            transaction_type="Credit"
        ).aggregate(
            total=Coalesce(Sum("amount"), ZERO_DECIMAL)
        )["total"]

        # ---------- TODAY REVENUE ----------
        today_revenue = Transaction.objects.filter(
            transaction_type="Credit",
            timestamp__gte=today_start
        ).aggregate(
            total=Coalesce(Sum("amount"), ZERO_DECIMAL)
        )["total"]

        # ---------- YESTERDAY REVENUE ----------
        yesterday_revenue = Transaction.objects.filter(
            transaction_type="Credit",
            timestamp__gte=yesterday_start,
            timestamp__lte=yesterday_end
        ).aggregate(
            total=Coalesce(Sum("amount"), ZERO_DECIMAL)
        )["total"]

        # ---------- TOTAL USERS ----------
        total_users = Account.objects.values("user").distinct().count()

        # ---------- ACTIVE ACCOUNTS ----------
        active_accounts = Account.objects.filter(status="Active").count()

        # ---------- BLOCKED ACCOUNTS ----------
        blocked_accounts = Account.objects.filter(status="Blocked").count()

        # ---------- TOTAL TRANSACTIONS ----------
        total_transactions = Transaction.objects.count()

        # ---------- RESPONSE ----------
        return Response({
            "revenue": {
                "total_revenue": total_revenue,
                "today_revenue": today_revenue,
                "yesterday_revenue": yesterday_revenue,
            },
            "users": {
                "total_users": total_users,
            },
            "accounts": {
                "active_accounts": active_accounts,
                "blocked_accounts": blocked_accounts,
            },
            "transactions": {
                "total_transactions": total_transactions,
            }
        })