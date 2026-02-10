from rest_framework import serializers
from .models import PaymentTransaction, Biller,UpiTransaction,SavedCreditCard, CreditCardTransaction,PAYMENT_TYPE_CHOICES
from .models import  RechargePlan, RechargeTransaction, RECHARGE_TYPE_CHOICES, PLAN_CATEGORY_CHOICES, OPERATOR_CHOICES, CIRCLE_CHOICES
from django.core.exceptions import ValidationError
import uuid



class BillerSerializer(serializers.ModelSerializer):
    class Meta:
        model = Biller
        fields = ['id', 'name', 'category']

# payments/serializers.py

class PaymentTransactionSerializer(serializers.ModelSerializer):
    biller_name = serializers.CharField(source='biller.name', read_only=True)

    class Meta:
        model = PaymentTransaction
        fields = ['id','transaction_id','payment_type','biller_name','account_number','bill_amount','status','created_at']
        read_only_fields = ['id','transaction_id','status','created_at']


# Serializer for handling the incoming POST request to initiate a payment

class BillPaymentInputSerializer(serializers.Serializer):
    payment_type = serializers.ChoiceField(choices=PAYMENT_TYPE_CHOICES)
    provider_id = serializers.PrimaryKeyRelatedField(
        queryset=Biller.objects.all(),
        source='biller'
    )
    account_number = serializers.CharField(max_length=50)
    bill_amount = serializers.DecimalField(max_digits=10, decimal_places=2)
    upi_pin = serializers.CharField(max_length=6, required=False, write_only=True)

    def validate_payment_type(self, value):
        if value not in ['BILLS', 'RECHARGE']:
             raise serializers.ValidationError("This endpoint only handles 'BILLS' and 'RECHARGE' types for now.")
        return value

# --- 1. Utility Serializer for Dropdown Choices ---

class DropdownChoicesSerializer(serializers.Serializer):
    """
    Returns all static choices for the Recharge dropdowns. 
    This is used to populate the initial form dropdowns (Type, Operator, Circle).
    """
    recharge_types = serializers.SerializerMethodField()
    operators = serializers.SerializerMethodField()
    circles = serializers.SerializerMethodField()
    plan_categories = serializers.SerializerMethodField()

    def get_recharge_types(self, obj):
        return [{"key": k, "value": v} for k, v in RECHARGE_TYPE_CHOICES]

    def get_operators(self, obj):
        return [{"key": k, "value": v} for k, v in OPERATOR_CHOICES]

    def get_circles(self, obj):
        return [{"key": k, "value": v} for k, v in CIRCLE_CHOICES]
    
    def get_plan_categories(self, obj):
        return [{"key": k, "value": v} for k, v in PLAN_CATEGORY_CHOICES]

# --- 2. Recharge Plan Serializer ---

class RechargePlanSerializer(serializers.ModelSerializer):
    """
    Serializes a single recharge plan, including display fields for choices.
    """
    operator_display = serializers.CharField(source='get_operator_display', read_only=True)
    recharge_type_display = serializers.CharField(source='get_recharge_type_display', read_only=True)
    circle_display = serializers.CharField(source='get_circle_display', read_only=True)
    plan_category_display = serializers.CharField(source='get_plan_category_display', read_only=True)

    class Meta:
        model = RechargePlan
        fields = [
            'id', 'amount', 'validity_days', 'data_gb_per_day', 'description', 
            'plan_category', 'plan_category_display',
            'operator', 'operator_display', 'recharge_type', 'recharge_type_display', 
            'circle', 'circle_display'
        ]

# --- 3. Recharge Input/Transaction Serializer ---
class RechargeInputSerializer(serializers.ModelSerializer):
    account_number = serializers.CharField(max_length=50, required=True)
    upi_pin = serializers.CharField(max_length=6, write_only=True, required=False)

    plan_amount = serializers.CharField(source='recharge_plan.amount', read_only=True)
    operator_name = serializers.CharField(source='recharge_plan.operator', read_only=True)
    recharge_plan_id = serializers.PrimaryKeyRelatedField(
        queryset=RechargePlan.objects.all(),
        source='recharge_plan',
        label="Select Plan"
    )

    class Meta:
        model = RechargeTransaction
        fields = [
            'recharge_plan', 'subscriber_id', 'account_number', 'upi_pin',
            'transaction_id', 'plan_amount', 'operator_name', 'status', 'created_at', 'recharge_plan_id',
              # add Stripe ID here
        ]
        read_only_fields = ['transaction_id', 'status', 'created_at', 'plan_amount', 'operator_name']

    def create(self, validated_data):
     validated_data.pop('upi_pin', None)  # frontend field
     user = self.context['request'].user
     validated_data.pop('user', None)  # remove if exists
  
    
     transaction = RechargeTransaction.objects.create(user=user, **validated_data)
    
    
     return transaction


class RechargeTransactionSerializer(serializers.ModelSerializer):
    plan_amount = serializers.DecimalField(source='recharge_plan.amount', read_only=True, max_digits=10, decimal_places=2)
    operator_name = serializers.CharField(source='recharge_plan.operator', read_only=True)

    class Meta:
        model = RechargeTransaction
        fields = [
            'id',  # internal DB id
            'transaction_id',  # Stripe PaymentIntent ID
            'subscriber_id',
            'plan_amount',
            'operator_name',
            'status',
            'created_at'
        ]
        read_only_fields = ['id', 'transaction_id', 'plan_amount', 'operator_name', 'status', 'created_at']
class UpiInputSerializer(serializers.Serializer):
    transaction_amount = serializers.DecimalField(max_digits=10, decimal_places=2)
    from_account_id = serializers.CharField(max_length=50)
    
    recipient_vpa = serializers.CharField(max_length=100, required=False, allow_blank=True)
    qr_data = serializers.CharField(max_length=500, required=False, allow_blank=True)
    
    qr_image = serializers.ImageField(required=False)  # optional image upload
    recipient_name = serializers.CharField(max_length=100, required=False, allow_blank=True)
    upi_pin = serializers.CharField(max_length=6, required=False, write_only=True)  # added

    def validate(self, data):
        recipient_vpa = data.get('recipient_vpa')
        qr_data = data.get('qr_data')
        qr_image = data.get('qr_image')

        # Must provide either VPA or QR (text or image)
        if not recipient_vpa and not qr_data and not qr_image:
            raise serializers.ValidationError(
                "Provide 'recipient_vpa', 'qr_data', or 'qr_image'."
            )

        if recipient_vpa and (qr_data or qr_image):
            raise serializers.ValidationError(
                "Cannot provide both 'recipient_vpa' and QR data/image."
            )

        return data

class UpiTransactionSerializer(serializers.ModelSerializer):
    """
    Serializes the final recorded UPI transaction.
    """
    class Meta:
        model = UpiTransaction
        fields = ['transaction_id', 'transaction_amount', 'from_account_id', 'recipient_vpa', 'recipient_name', 'qr_data', 'status', 'created_at']
        read_only_fields = ['transaction_id', 'status', 'created_at']        


# --- NEW: Credit Card Serializers ---

class SavedCreditCardSerializer(serializers.ModelSerializer):
    """
    Serializer for listing and creating saved credit card details.
    When creating, it expects the full card number to calculate the last 4 digits.
    """
    full_card_number = serializers.CharField(
        write_only=True, 
        min_length=13, 
        max_length=19, 
        label="Full Card Number (for input only)"
    )

    class Meta:
        model = SavedCreditCard
        fields = [
            'id', 'card_holder_name', 'masked_card_number', 'card_network', 
            'expiry_month', 'expiry_year', 'is_active', 'full_card_number'
        ]
        read_only_fields = ['masked_card_number', 'card_network', 'is_active']
        extra_kwargs = {
            'expiry_month': {'max_length': 2},
            'expiry_year': {'max_length': 4},
        }

    def create(self, validated_data):
        # Extract the full card number (write_only field)
        full_card_number = validated_data.pop('full_card_number')
        
        # Calculate the masked number (last 4 digits)
        masked_card_number = full_card_number[-4:]
        
        # NOTE: In a real system, card network detection would happen here.
        validated_data['masked_card_number'] = masked_card_number
        validated_data['user'] = self.context['request'].user
        
        # Remove primary key field if present (shouldn't be, but safe practice)
        validated_data.pop('id', None)

        return SavedCreditCard.objects.create(**validated_data)


class CreditCardBillInputSerializer(serializers.Serializer):
    """
    Handles the input data for credit card bill payment.
    Requires either full card details or a saved_card_id + CVV.
    """
    transaction_amount = serializers.DecimalField(max_digits=10, decimal_places=2)
    
    # Required for all transactions
    from_account_id = serializers.CharField(max_length=50) 
    
    # Scenario 1: Using a saved card
    saved_card_id = serializers.PrimaryKeyRelatedField(
        queryset=SavedCreditCard.objects.all(),
        required=False,
        allow_null=True
    )
    cvv = serializers.CharField(max_length=4) # Always required
    
    # Scenario 2: Entering new card details (required if saved_card_id is null)
    card_holder_name = serializers.CharField(max_length=100, required=False)
    full_card_number = serializers.CharField(max_length=19, required=False)
    expiry_month = serializers.CharField(max_length=2, required=False)
    expiry_year = serializers.CharField(max_length=4, required=False)


    def validate(self, data):
        saved_card_id = data.get('saved_card_id')
        full_card_number = data.get('full_card_number')

        if saved_card_id:
            # If using a saved card, check CVV is present (already validated by field)
            # The remaining card details are fetched from the saved card object
            pass
        elif full_card_number:
            # If using a new card, check all required fields are present
            required_new_card_fields = [
                'card_holder_name', 'expiry_month', 'expiry_year'
            ]
            for field in required_new_card_fields:
                if not data.get(field):
                    raise serializers.ValidationError({
                        field: "This field is required when submitting a new card."
                    })
        else:
            raise serializers.ValidationError(
                "Either 'saved_card_id' or complete new card details ('full_card_number', 'card_holder_name', 'expiry_month', 'expiry_year') must be provided."
            )

        return data


class CreditCardTransactionSerializer(serializers.ModelSerializer):
    """
    Serializes the final recorded Credit Card Transaction.
    """
    masked_card_number = serializers.CharField(source='saved_card.masked_card_number', read_only=True)
    card_holder = serializers.CharField(source='saved_card.card_holder_name', read_only=True)

    class Meta:
        model = CreditCardTransaction
        fields = [
            'transaction_id', 'transaction_amount', 'masked_card_number', 
            'card_holder', 'status', 'created_at'
        ]
        read_only_fields = ['transaction_id', 'status', 'created_at']        
        