import uuid
from rest_framework import generics, status
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.db import transaction
from django.http import Http404
from django.db.models import Q
from django.db import transaction
from .permissions import IsAdminOrSelf

from .models import PaymentTransaction, Biller,RechargePlan, RechargeTransaction,UpiTransaction,CreditCardTransaction,SavedCreditCard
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
import uuid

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
    """
    GET: List user's or all payment transactions.
    POST: Initiate a new bill payment.
    """
    serializer_class = PaymentTransactionSerializer
    permission_classes = [IsAuthenticated, IsAdminOrSelf]

    def get_queryset(self):
        """
        Returns the queryset based on user role (admin vs self).
        """
        user = self.request.user

        # Admin (is_superuser or is_staff) sees all transactions
        if user.is_superuser or user.is_staff:
            return PaymentTransaction.objects.all()
        
        # Self user sees only their own transactions
        return PaymentTransaction.objects.filter(user=user)

    def post(self, request, *args, **kwargs):
        """
        Handles the POST request to create a new payment transaction.
        """
        input_serializer = BillPaymentInputSerializer(data=request.data)
        input_serializer.is_valid(raise_exception=True)
        validated_data = input_serializer.validated_data
        upi_pin = validated_data['upi_pin']
        if len(upi_pin) not in [4, 6]:
           return Response({"detail": "Invalid UPI PIN"}, status=400)

        # Use atomic transaction to ensure all database operations succeed or fail together
        try:
            with transaction.atomic():
                # 1. Simulate Payment Gateway processing (This is where the real external API call happens)
                # For now, we simulate success.
                simulated_status = 'SUCCESS'
                
                # 2. Create the Transaction record
                new_transaction = PaymentTransaction.objects.create(
                    user=request.user,
                    payment_type=validated_data['payment_type'],
                    biller=validated_data['biller'],
                    account_number=validated_data['account_number'],
                    bill_amount=validated_data['bill_amount'],
                    transaction_id=uuid.uuid4(), # Generate unique ID
                    status=simulated_status
                )
                
                # 3. Serialize and return the created transaction
                output_serializer = PaymentTransactionSerializer(new_transaction)
                return Response(output_serializer.data, status=status.HTTP_201_CREATED)

        except Exception as e:
            print(f"Payment processing failed: {e}")
            # If the transaction fails, the state will be automatically rolled back due to transaction.atomic()
            return Response(
                {"detail": "Payment processing failed due to a system error."}, 
                status=status.HTTP_400_BAD_REQUEST
            )
        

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

# --- 3. View to Initiate Recharge Transaction (POST) ---

class RechargeInitiateView(generics.CreateAPIView):
    """
    POST: Initiates a recharge transaction using a selected plan.
    """
    serializer_class = RechargeTransactionSerializer
    permission_classes = [IsAuthenticated]

    def create(self, request, *args, **kwargs):
        input_serializer = RechargeInputSerializer(data=request.data)
        input_serializer.is_valid(raise_exception=True)
        validated_data = input_serializer.validated_data
        
        recharge_plan = validated_data['recharge_plan'] # The Plan object fetched by the serializer
        
        # Ensure the amount is set correctly from the plan if not provided
        transaction_amount = validated_data.get('transaction_amount', recharge_plan.amount)
        upi_pin = validated_data['upi_pin']
        if len(upi_pin) not in [4, 6]:
            return Response({"detail": "Invalid UPI PIN"}, status=400)




        try:
            with transaction.atomic():
                # 1. Simulate Recharge Gateway processing (SUCCESS/FAILED)
                simulated_status = 'SUCCESS' 
                
                # 2. Create the Recharge Transaction record
                new_transaction = RechargeTransaction.objects.create(
                    user=request.user,
                    recharge_plan=recharge_plan,
                    subscriber_id=validated_data['subscriber_id'],
                    transaction_amount=transaction_amount,
                    transaction_id=uuid.uuid4(), 
                    status=simulated_status
                )
                
                output_serializer = RechargeTransactionSerializer(new_transaction)
                return Response(output_serializer.data, status=status.HTTP_201_CREATED)

        except Exception as e:
            print(f"Recharge processing failed: {e}")
            return Response(
                {"detail": "Recharge processing failed due to a system error."}, 
                status=status.HTTP_400_BAD_REQUEST
            )
        
class UpiInitiateView(generics.CreateAPIView):
    """
    POST: Initiates a UPI payment via VPA, QR string, or QR image upload.
    """
    serializer_class = UpiTransactionSerializer
    permission_classes = [IsAuthenticated]

    def create(self, request, *args, **kwargs):
        input_serializer = UpiInputSerializer(data=request.data)
        input_serializer.is_valid(raise_exception=True)
        validated_data = input_serializer.validated_data

        transaction_amount = validated_data['transaction_amount']
        from_account_id = validated_data['from_account_id']
        recipient_vpa = validated_data.get('recipient_vpa')
        qr_data = validated_data.get('qr_data')
        qr_image = validated_data.get('qr_image')  # optional image upload
        recipient_name = validated_data.get('recipient_name')
        upi_pin = validated_data['upi_pin']
        if len(upi_pin) not in [4, 6]:
            return Response(
                {"detail": "Invalid UPI PIN"},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Decode QR image if provided and no qr_data
        if qr_image and not qr_data:
            try:
                image = Image.open(qr_image)
                decoded_objs = decode(image)
                if decoded_objs:
                    qr_data = decoded_objs[0].data.decode('utf-8')
                else:
                    return Response(
                        {"detail": "QR code could not be decoded."},
                        status=status.HTTP_400_BAD_REQUEST
                    )
            except Exception as e:
                return Response(
                    {"detail": f"Failed to read QR image: {str(e)}"},
                    status=status.HTTP_400_BAD_REQUEST
                )

        # Ensure either VPA or QR data is provided
        if not recipient_vpa and not qr_data:
            return Response(
                {"detail": "Either 'recipient_vpa' or 'qr_data' must be provided."},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            with transaction.atomic():
                simulated_status = 'PENDING'  # UPI PIN step not done yet

                new_transaction = UpiTransaction.objects.create(
                    user=request.user,
                    transaction_amount=transaction_amount,
                    from_account_id=from_account_id,
                    recipient_vpa=recipient_vpa,
                    qr_data=qr_data,
                    recipient_name=recipient_name,
                    transaction_id=uuid.uuid4(),
                    status=simulated_status
                )

                output_serializer = UpiTransactionSerializer(new_transaction)
                return Response(output_serializer.data, status=status.HTTP_201_CREATED)

        except Exception as e:
            return Response(
                {"detail": f"UPI payment processing failed due to a system error: {str(e)}"},
                status=status.HTTP_400_BAD_REQUEST
            )
        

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
    """
    POST: Initiates a Credit Card Bill Payment transaction.
    Accepts either full card details or a saved_card_id + CVV.
    """
    serializer_class = CreditCardTransactionSerializer
    permission_classes = [IsAuthenticated]

    def create(self, request, *args, **kwargs):
        input_serializer = CreditCardBillInputSerializer(data=request.data, context={'request': request})
        input_serializer.is_valid(raise_exception=True)
        validated_data = input_serializer.validated_data

        # Data extraction
        transaction_amount = validated_data['transaction_amount']
        from_account_id = validated_data['from_account_id']
        saved_card = validated_data.get('saved_card_id')
        cvv = validated_data['cvv']
        upi_pin = validated_data['upi_pin']
        if len(upi_pin) not in [4, 6]:
           return Response({"detail": "Invalid UPI PIN"}, status=400)


        # Determine the full card number to be passed to the gateway simulation
        if saved_card:
            # NOTE: In a real system, you'd fetch the decrypted tokenized card number
            # here. Since we don't store the full number, we just use a placeholder
            # derived from the last 4 digits for logging the transaction.
            full_card_number_sent = f"XXXX-XXXX-XXXX-{saved_card.masked_card_number}"
        else:
            # New card submission
            full_card_number_sent = validated_data['full_card_number']
            # Optional: Simulate saving the new card if the user opted in (not implemented here)
        
        # NOTE: CVV and Expiry are used for validation but not stored in the final transaction model

        try:
            with transaction.atomic():
                # 1. Simulate CC Payment Gateway processing (including CVV check)
                # Success assumed for demonstration purposes.
                simulated_status = 'SUCCESS' 
                
                # 2. Create the Credit Card Transaction record
                new_transaction = CreditCardTransaction.objects.create(
                    user=request.user,
                    saved_card=saved_card, # Can be None if a new card was used
                    transaction_amount=transaction_amount,
                    # Storing the card number used for the transaction simulation (first 16 chars)
                    full_card_number_sent=full_card_number_sent[:16], 
                    status=simulated_status
                )
                
                output_serializer = CreditCardTransactionSerializer(new_transaction)
                return Response(output_serializer.data, status=status.HTTP_201_CREATED)

        except Exception as e:
            print(f"Credit Card Bill Payment failed: {e}")
            return Response(
                {"detail": "Credit card bill payment processing failed due to a system error."}, 
                status=status.HTTP_400_BAD_REQUEST
            )        