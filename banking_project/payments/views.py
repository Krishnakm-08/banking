import uuid
import logging
from rest_framework import generics, status
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated,AllowAny
from django.db import transaction
from django.http import Http404
from django.db.models import Q
from .permissions import IsAdminOrSelf
from django.views.decorators.csrf import csrf_exempt
from django.http import HttpResponse
from decimal import Decimal
from django.utils import timezone
import razorpay
import json
from django.db import transaction as db_transaction


from .models import (PaymentTransaction, Biller,RechargePlan, 
                     RechargeTransaction,UpiTransaction,CreditCardTransaction,
                     SavedCreditCard)
from .serializers import (
    DropdownChoicesSerializer, 
    RechargePlanSerializer, 
    RechargeInputSerializer,
    RechargeTransactionSerializer,
    UpiInputSerializer, 
    UpiTransactionSerializer,
    BillerSerializer,
    PaymentTransactionSerializer,
    BillPaymentInputSerializer,
    SavedCreditCardSerializer, # New Import
    CreditCardBillInputSerializer, # New Import
    CreditCardTransactionSerializer ,# New Import
)
from PIL import Image
from pyzbar.pyzbar import decode
from django.conf import settings
from django.http import JsonResponse
from rest_framework.views import APIView
from accounts.models import Account

from transfer.models import Transaction
from accounts.models import Deposit
from investment.models import FixedDeposit, MutualFundInvestment, GovernmentInvestment
from loan.permissions import IsAdmin,IsSubAdmin,IsUserRole
# from .utils import create_stripe_payment
from rest_framework.decorators import api_view
import hmac
import hashlib
# STRIPE_WEBHOOK_SECRET = "whsec_31c06fb779b7daccb6ca35b389afa40a507cb5f230507d03d3cf946b880191e9" 

# stripe.api_key = settings.STRIPE_SECRET_KEY

def _resolve_model(app_name, object_type):
    """
    Safely resolve model from MODEL_MAPPING. Returns model class or None.
    """
    try:
        return MODEL_MAPPING[app_name][object_type]
    except Exception:
        return None

# stripe.api_key = settings.STRIPE_SECRET_KEY
# WEBHOOK_SECRET = "whsec_xxxxxxxxxxxxx" 

logger = logging.getLogger(__name__)
class BillerListView(generics.ListAPIView):
    """
    GET: List all active Billers (Providers) to populate the dropdown menus.
    This can be filtered by 'category' if needed later (e.g., /billers/?category=Electricity)
    """
    queryset = Biller.objects.filter(is_active=True).order_by('name')
    serializer_class = BillerSerializer
    # Usually, Biller list is public or authenticated-only data
    permission_classes = [IsAuthenticated]

class BillPaymentListCreateView(generics.ListCreateAPIView):
    permission_classes = [AllowAny]
    queryset = PaymentTransaction.objects.all()
    serializer_class = PaymentTransactionSerializer

    def get_queryset(self):
        return PaymentTransaction.objects.filter(user=self.request.user)

    def create(self, request, *args, **kwargs):
        serializer = BillPaymentInputSerializer(data=request.data)
        
        serializer.is_valid(raise_exception=True)

        biller = serializer.validated_data['biller']
        account_number = serializer.validated_data['account_number']
        bill_amount = serializer.validated_data['bill_amount']
        payment_type = serializer.validated_data['payment_type']
        upi_pin = serializer.validated_data.get('upi_pin')

        transaction = PaymentTransaction.objects.create(
            user=request.user,
            biller=biller,
            account_number=account_number,
            bill_amount=bill_amount,
            payment_type=payment_type,
            status='PENDING'
        )

        # --- Razorpay Integration ---
        
        client = razorpay.Client(auth=(settings.RAZORPAY_KEY_ID, settings.RAZORPAY_KEY_SECRET))
        order = client.order.create({
            "amount": int(bill_amount * 100),
            "currency": "INR",
            "payment_capture": 1
        })

        transaction.razorpay_order_id = order['id']
        transaction.save()

        return Response({
            "transaction": PaymentTransactionSerializer(transaction).data,
            "order_id": order["id"],
            "key": settings.RAZORPAY_KEY_ID,
            "amount": bill_amount
        }, status=201)
    
class DropdownChoicesView(generics.GenericAPIView):
    """
    GET: Returns all static choices (Recharge Type, Operator, Circle, Plan Categories) 
    defined in the model choices for populating the initial form.
    """
    permission_classes = [IsAuthenticated] 

    def get(self, request, *args, **kwargs):
        # We pass an empty instance because this serializer generates static data
        serializer = DropdownChoicesSerializer(instance={}) 
        return Response(serializer.data, status=status.HTTP_200_OK)

# --- 2. View to List and Filter Recharge Plans ---

class RechargePlanListView(generics.ListAPIView):
    """
    GET: Lists all Recharge Plans. Supports filtering and searching.
    
    Query Params for Filtering (based on form inputs):
    - type: (e.g., MOBILE, DTH)
    - operator: (e.g., JIO, AIRTEL)
    - circle: (e.g., MH, DL)
    
    Query Params for Searching/Filtering Plans (based on plan section):
    - category: (e.g., UNLIMITED, TOPUP)
    - search: (Searches description and amount)
    """
    serializer_class = RechargePlanSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        queryset = RechargePlan.objects.all()
        params = self.request.query_params

        # 1. Filter by Form Selections (Mandatory filters in a real app)
        recharge_type = params.get('type')
        operator = params.get('operator')
        circle = params.get('circle')

        if recharge_type:
            queryset = queryset.filter(recharge_type__iexact=recharge_type)
        if operator:
            queryset = queryset.filter(operator__iexact=operator)
        if circle:
            queryset = queryset.filter(circle__iexact=circle)

        # 2. Filter by Plan Category (Matching the tab selection in the screenshot)
        category = params.get('category')
        if category:
            queryset = queryset.filter(plan_category__iexact=category)

        # 3. Search functionality (Matching the 'Search for Plan' input)
        search_term = params.get('search')
        if search_term:
            # Q object allows combining lookups with OR
            queryset = queryset.filter(
                Q(description__icontains=search_term) | 
                Q(amount__icontains=search_term) 
            )

        return queryset.order_by('amount')

class RechargeInitiateView(generics.CreateAPIView):
    serializer_class = RechargeInputSerializer

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        transaction = serializer.save(user=request.user)

    
        client = razorpay.Client(auth=(settings.RAZORPAY_KEY_ID, settings.RAZORPAY_KEY_SECRET))
        order = client.order.create({
            "amount": int(transaction.recharge_plan.amount * 100),
            "currency": "INR",
            "payment_capture": 1
        })

        transaction.razorpay_order_id = order['id']
        transaction.save()

        output_serializer = RechargeTransactionSerializer(transaction)
        return Response({
            "transaction": output_serializer.data,
            "order_id": order["id"],
            "key": settings.RAZORPAY_KEY_ID,
            "amount": transaction.recharge_plan.amount
        }, status=201)

class UpiInitiateView(generics.CreateAPIView):
    serializer_class = UpiTransactionSerializer
    permission_classes = [IsAuthenticated, IsUserRole]

    def create(self, request, *args, **kwargs):
        input_serializer = UpiInputSerializer(data=request.data)
        input_serializer.is_valid(raise_exception=True)
        validated_data = input_serializer.validated_data

        transaction_amount = validated_data['transaction_amount']
        from_account_id = validated_data['from_account_id']
        recipient_vpa = validated_data.get('recipient_vpa')
        qr_data = validated_data.get('qr_data')
        qr_image = validated_data.get('qr_image')
        recipient_name = validated_data.get('recipient_name')
        upi_pin = validated_data.get('upi_pin')

        # Decode QR image if provided and qr_data empty
        if qr_image and not qr_data:

            image = Image.open(qr_image)
            decoded_objs = decode(image)
            if decoded_objs:
                qr_data = decoded_objs[0].data.decode('utf-8')
            else:
                return Response({"detail": "QR code could not be decoded."}, status=400)

        if not recipient_vpa and not qr_data:
            return Response({"detail": "Either 'recipient_vpa' or 'qr_data' must be provided."}, status=400)

        try:
            from django.db import transaction as db_transaction
           
            with db_transaction.atomic():
                new_transaction = UpiTransaction.objects.create(
                    user=request.user,
                    transaction_amount=transaction_amount,
                    from_account_id=from_account_id,
                    recipient_vpa=recipient_vpa,
                    qr_data=qr_data,
                    recipient_name=recipient_name,
                    status='PENDING'
                )

                client = razorpay.Client(auth=(settings.RAZORPAY_KEY_ID, settings.RAZORPAY_KEY_SECRET))
                order = client.order.create({
                    "amount": int(transaction_amount * 100),
                    "currency": "INR",
                    "payment_capture": 1
                })

                new_transaction.razorpay_order_id = order['id']
                new_transaction.save()

                output_serializer = UpiTransactionSerializer(new_transaction)
                return Response({
                    "transaction": output_serializer.data,
                    "order_id": order["id"],
                    "key": settings.RAZORPAY_KEY_ID,
                    "amount": transaction_amount
                }, status=201)

        except Exception as e:
            return Response({"detail": f"UPI payment failed: {str(e)}"}, status=400)

        

class SavedCreditCardListCreateView(generics.ListCreateAPIView):
    """
    GET: Lists all saved (masked) credit cards for the authenticated user.
    POST: Saves a new credit card using the input serializer (which requires the full number).
    """
    serializer_class = SavedCreditCardSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        # Only show active cards belonging to the current user
        return SavedCreditCard.objects.filter(user=self.request.user, is_active=True).order_by('-added_at')

    def perform_create(self, serializer):
        # The serializer's create method handles setting the masked number and user
        serializer.save(user=self.request.user)

# --- 5. NEW: Credit Card Views ---
class CreditCardBillInitiateView(generics.CreateAPIView):
    serializer_class = CreditCardTransactionSerializer
    permission_classes = [IsAuthenticated, IsUserRole]

    def create(self, request, *args, **kwargs):
        input_serializer = CreditCardBillInputSerializer(data=request.data, context={'request': request})
        input_serializer.is_valid(raise_exception=True)
        validated_data = input_serializer.validated_data

        transaction_amount = validated_data['transaction_amount']
        from_account_id = validated_data['from_account_id']
        saved_card = validated_data.get('saved_card_id')
        full_card_number = validated_data.get('full_card_number')
        cvv = validated_data['cvv']

        # Determine full_card_number_sent
        if saved_card:
            full_card_number_sent = f"XXXX-XXXX-XXXX-{saved_card.masked_card_number}"
        else:
            full_card_number_sent = full_card_number

        try:
            
     
            with db_transaction.atomic():
                new_transaction = CreditCardTransaction.objects.create(
                    user=request.user,
                    saved_card=saved_card,
                    transaction_amount=transaction_amount,
                    full_card_number_sent=full_card_number_sent[:16],
                    status='PENDING',
                
                )

                client = razorpay.Client(auth=(settings.RAZORPAY_KEY_ID, settings.RAZORPAY_KEY_SECRET))
                order = client.order.create({
                    "amount": int(transaction_amount * 100),
                    "currency": "INR",
                    "payment_capture": 1
                })

                new_transaction.razorpay_order_id = order['id']
                new_transaction.save()

                output_data = CreditCardTransactionSerializer(new_transaction).data
                output_data.update({
                    "order_id": order["id"],
                    "key": settings.RAZORPAY_KEY_ID,
                    "amount": transaction_amount
                })

                return Response(output_data, status=201)

        except Exception as e:
            return Response({"detail": f"Credit Card payment failed: {str(e)}"}, status=400)


MODEL_MAPPING = {
    "investment": {
        "mutualfund": MutualFundInvestment,
        "fixeddeposit": FixedDeposit,
        "govbond": GovernmentInvestment,
    },
    "accounts": {"deposit": Deposit},
    "transfer": {"transaction": Transaction},
    "payment": {
        "payment": PaymentTransaction,
        "recharge": RechargeTransaction,
        "upi": UpiTransaction,
        "creditcard": CreditCardTransaction,
    },
}





# @csrf_exempt
# def stripe_webhook(request):
#     payload = request.body
#     sig_header = request.META.get("HTTP_STRIPE_SIGNATURE")

#     try:
#         event = stripe.Webhook.construct_event(
#             payload,
#             sig_header,
#             settings.STRIPE_WEBHOOK_SECRET
#         )
#     except Exception:
#         return HttpResponse(status=400)

#     # Only care about successful payments
#     if event["type"] != "payment_intent.succeeded":
#         return HttpResponse(status=200)

#     intent = event["data"]["object"]

#     model_name = intent["metadata"].get("model")
#     db_id = intent["metadata"].get("db_id")

#     MODEL_MAP = {
#         "payment": PaymentTransaction,
#         "recharge": RechargeTransaction,
#         "upi": UpiTransaction,
#         "creditcard": CreditCardTransaction,
#     }

#     model = MODEL_MAP.get(model_name)
#     if not model:
#         return HttpResponse(status=200)

#     try:
#         with transaction.atomic():
#             txn = model.objects.select_for_update().get(id=db_id)

#             # IMPORTANT: prevent double credit
#             if txn.status == "PAID":
#                 return HttpResponse(status=200)

#             txn.status = "PAID"
#             txn.stripe_payment_intent = intent["id"]
#             txn.save()

#             run_business_logic(txn)

#     except model.DoesNotExist:
#         pass

#     return HttpResponse(status=200)




# def run_business_logic(txn):
#     if isinstance(txn, PaymentTransaction):
#         # bill payment
#         pass

#     elif isinstance(txn, RechargeTransaction):
#         pass

#     elif isinstance(txn, UpiTransaction):
#         pass

#     elif isinstance(txn, CreditCardTransaction):
#         pass



        







# class VerifyPayment(APIView):
#     def post(self, request):
#         data = request.data

#         generated_signature = hmac.new(
#             settings.RAZORPAY_KEY_SECRET.encode(),
#             f"{data['razorpay_order_id']}|{data['razorpay_payment_id']}".encode(),
#             hashlib.sha256
#         ).hexdigest()

#         payment = RazorpayPayment.objects.get(
#             razorpay_order_id=data["razorpay_order_id"]
#         )

#         if generated_signature == data["razorpay_signature"]:
#             payment.status = "SUCCESS"
#             payment.razorpay_payment_id = data["razorpay_payment_id"]
#             payment.razorpay_signature = data["razorpay_signature"]
#             payment.save()

#             return Response({"status": "Payment successful"})
#         else:
#             payment.status = "FAILED"
#             payment.save()
#             return Response({"status": "Payment failed"}, status=400)

# @csrf_exempt
# def razorpay_webhook(request):
#     payload = request.body
#     signature = request.headers.get("X-Razorpay-Signature")

#     # 1️⃣ Verify webhook signature (SECURITY)
#     try:
#         razorpay.Client(auth=(
#             settings.RAZORPAY_KEY_ID,
#             settings.RAZORPAY_KEY_SECRET
#         )).utility.verify_webhook_signature(
#             payload,
#             signature,
#             settings.RAZORPAY_WEBHOOK_SECRET
#         )
#     except Exception:
#         return HttpResponse(status=400)

#     data = json.loads(payload)

#     # 2️⃣ Only handle successful captured payments
#     if data.get("event") != "payment.captured":
#         return HttpResponse(status=200)

#     order_id = data["payload"]["payment"]["entity"]["order_id"]

#     # 3️⃣ Try to resolve transaction from ALL payment tables
#     MODEL_LIST = [
#         PaymentTransaction,
#         RechargeTransaction,
#         UpiTransaction,
#         CreditCardTransaction,
#     ]

#     for model in MODEL_LIST:
#         try:
#             with db_transaction.atomic():
#                 txn = model.objects.select_for_update().get(
#                     razorpay_order_id=order_id
#                 )

#                 # 🔒 Prevent double processing
#                 if txn.status == "SUCCESS":
#                     return HttpResponse(status=200)

#                 # ✅ Mark as successful
#                 txn.status = "SUCCESS"
#                 txn.save()

#                 # 🔁 Run business logic
#                 try:
#                     run_business_logic(txn)
#                 except Exception as e:
#                     logger.error(f"Business logic failed for txn {txn.id}: {str(e)}")
#                     # Optionally revert txn.status or handle failed business logic here

#                 return HttpResponse(status=200)

#         except model.DoesNotExist:
#             continue

#     # Order ID not found in DB (safe ignore)
#     return HttpResponse(status=200)

def run_business_logic(txn):
    if isinstance(txn, PaymentTransaction):
        txn.biller.mark_as_paid(txn.account_number, txn.bill_amount)

    elif isinstance(txn, RechargeTransaction):
        txn.user_account.balance += txn.recharge_plan.amount
        txn.user_account.save()

    elif isinstance(txn, UpiTransaction):
        sender = Account.objects.get(id=txn.from_account_id)
        recipient = Account.objects.get(vpa=txn.recipient_vpa)
        sender.balance -= txn.transaction_amount
        recipient.balance += txn.transaction_amount
        sender.save()
        recipient.save()

    elif isinstance(txn, CreditCardTransaction):
        txn.saved_card.balance -= txn.transaction_amount
        txn.saved_card.save()



class VerifyRazorpayPayment(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        data = request.data

        order_id = data.get("razorpay_order_id")
        payment_id = data.get("razorpay_payment_id")
        signature = data.get("razorpay_signature")

        if not all([order_id, payment_id, signature]):
            return Response({"error": "Invalid data"}, status=400)

        generated_signature = hmac.new(
            settings.RAZORPAY_KEY_SECRET.encode(),
            f"{order_id}|{payment_id}".encode(),
            hashlib.sha256
        ).hexdigest()

        if generated_signature != signature:
            return Response({"status": "FAILED"}, status=400)

        # ✅ FIND TRANSACTION (ANY TABLE)
        txn = (
            PaymentTransaction.objects.filter(razorpay_order_id=order_id).first()
            or RechargeTransaction.objects.filter(razorpay_order_id=order_id).first()
            or UpiTransaction.objects.filter(razorpay_order_id=order_id).first()
            or CreditCardTransaction.objects.filter(razorpay_order_id=order_id).first()
        )

        if not txn:
            return Response({"error": "Transaction not found"}, status=404)

        if txn.status == "SUCCESS":
            return Response({"status": "Already processed"})

        txn.status = "SUCCESS"
        txn.save()

        # 🔁 Optional business logic later
        # run_business_logic(txn)

        return Response({"status": "SUCCESS"})

