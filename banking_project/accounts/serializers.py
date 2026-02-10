from rest_framework import serializers
from .models import Branch, Account
from django.core.validators import FileExtensionValidator
from django.core.cache import cache
from django.contrib.auth.password_validation import validate_password
from django.core.validators import MinValueValidator

class BranchSerializer(serializers.ModelSerializer):
    class Meta:
        model = Branch
        fields = ('name', 'ifsc_code')


class AccountCreateSerializer(serializers.ModelSerializer):
    branch = serializers.PrimaryKeyRelatedField(queryset=Branch.objects.all())
    ifsc_code = serializers.CharField(read_only=True)
    
    # Add all required customer details for Admin POST
    full_name = serializers.CharField(max_length=150, required=True)
    customer_id = serializers.CharField(max_length=15, required=True)
    dob = serializers.DateField(required=True)
    mobile_number = serializers.CharField(max_length=15, required=True)
    address = serializers.CharField(max_length=255, required=True)
    email = serializers.EmailField(required=True)
    
    # File uploads
    customer_photo = serializers.ImageField(required=True, validators=[
        FileExtensionValidator(allowed_extensions=['jpg','jpeg','png'])
    ])
    aadhaar_front = serializers.FileField(required=True, validators=[
        FileExtensionValidator(allowed_extensions=['pdf','jpg','jpeg','png'])
    ])
    aadhaar_back = serializers.FileField(required=True, validators=[
        FileExtensionValidator(allowed_extensions=['pdf','jpg','jpeg','png'])
    ])
    pan_card = serializers.FileField(required=True, validators=[
        FileExtensionValidator(allowed_extensions=['pdf','jpg','jpeg','png'])
    ])
    address_proof = serializers.FileField(required=True, validators=[
        FileExtensionValidator(allowed_extensions=['pdf','jpg','jpeg','png'])
    ])
    
    class Meta:
        model = Account
        fields = [
             'id','full_name', 'customer_id', 'dob', 'mobile_number', 'address', 'email',
            'account_number', 'opening_date', 'account_type', 'opening_balance', 'current_balance', 
            'interest_rate', 'status', 'branch', 'ifsc_code', 
            'nominee_name', 'nominee_relationship', 'nominee_dob', 'nominee_contact',
            'customer_photo', 'aadhaar_front', 'aadhaar_back', 'pan_card', 'address_proof'
        ]
        
        read_only_fields = ( 'id','ifsc_code', 'current_balance', 'opening_date','email','account_number','mobile_number','customer_id')
    def validate(self, data):
    # Only validate if 'account_type' is provided
     account_type = data.get('account_type')
     if account_type and account_type not in ['Savings','FixedDeposit','Current']:
        raise serializers.ValidationError({"account_type": "Invalid account type."})
    
    # Only validate if 'status' is provided
     status_val = data.get('status')
     if status_val and status_val not in ['Active','Frozen','Closed']:
        raise serializers.ValidationError({"status": "Invalid account status."})
    
    # Ensure all required files are uploaded if they are provided
     required_files = ['customer_photo','aadhaar_front','aadhaar_back','pan_card','address_proof']
     for f in required_files:
        if f in data and not data.get(f):
            raise serializers.ValidationError({f: f"{f.replace('_',' ').title()} is required."})
    
     return data


    def create(self, validated_data):
        branch = validated_data.get('branch')
        validated_data['ifsc_code'] = branch.ifsc_code
        validated_data['current_balance'] = validated_data.get('opening_balance', 0.00)
        account = Account.objects.create(**validated_data)
        return account
    

class CustomerAccountListSerializer(serializers.ModelSerializer):
    class Meta:
        model = Account
        fields = [
            "id",
            "customer_id",
            "full_name",
            "mobile_number",
            "email",
            "address",
            "account_number",
            "account_type",
            "opening_date",
            "current_balance",
            "status",
            "branch",
        ]




class DepositRequestSerializer(serializers.Serializer):
    """
    Serializer to handle the initial deposit data based on the chosen method.
    """
    # The account where the funds are being added. 
    # Assumed to be the logged-in user's account with a fixed Account No. in the UI
    # We validate this account is active and belongs to the user.
    target_account_id = serializers.IntegerField(
        help_text="The ID of the user's account to credit."
    )
    
    deposit_method = serializers.ChoiceField(
        choices=['UPI', 'Debit Card', 'Net Banking'],
        required=True
    )
    amount = serializers.DecimalField(
        max_digits=15, 
        decimal_places=2, 
        min_value=1.00,
        validators=[MinValueValidator(1.00)]
    )

    # UPI Fields (Required if method is UPI)
    upi_id = serializers.CharField(max_length=50, required=False)

    # Debit Card Fields (Required if method is Debit Card)
    card_number = serializers.CharField(max_length=16, required=False)
    expiry_date = serializers.CharField(max_length=5, required=False, help_text="MM/YY format")
    cvv = serializers.CharField(max_length=4, required=False)
    cardholder_name = serializers.CharField(max_length=150, required=False)

    def validate(self, data):
        # 1. Validate target account
        request = self.context.get('request')
        try:
            target_account = Account.objects.get(
                id=data['target_account_id'],
                user=request.user,
                status='Active'
            )
        except Account.DoesNotExist:
            raise serializers.ValidationError({"target_account_id": "Invalid or inactive account selected."})

        # 2. Method-specific validation
        method = data['deposit_method']
        
        if method == 'UPI':
            if not data.get('upi_id'):
                raise serializers.ValidationError({"upi_id": "UPI ID is required for UPI deposit."})
            # Basic UPI ID format check (optional but recommended)
            if '@' not in data['upi_id']:
                raise serializers.ValidationError({"upi_id": "Invalid UPI ID format."})
                
        elif method == 'Debit Card':
            required_fields = ['card_number', 'expiry_date', 'cvv', 'cardholder_name']
            missing = [f for f in required_fields if not data.get(f)]
            if missing:
                raise serializers.ValidationError({f: f"{f.replace('_', ' ').title()} is required for Debit Card deposit."})
            
            # Basic Card checks
            if not data['card_number'].isdigit() or len(data['card_number']) != 16:
                 raise serializers.ValidationError({"card_number": "Card number must be 16 digits."})
            if not data['cvv'].isdigit() or not (3 <= len(data['cvv']) <= 4):
                 raise serializers.ValidationError({"cvv": "CVV must be 3 or 4 digits."})
                 
        elif method == 'Net Banking':
             # Logic for Net Banking goes here (e.g., redirect URL)
             pass
             
        # Attach the account object to be used in the view
        data['target_account'] = target_account
        return data


class OTPVerifySerializer(serializers.Serializer):
    """
    Serializer to verify the OTP sent to the user's email.
    """
    session_token = serializers.UUIDField(required=True, help_text="Token returned from the deposit request step.")
    otp = serializers.CharField(max_length=6, min_length=6)
    
    def validate_otp(self, value):
        if not value.isdigit():
            raise serializers.ValidationError("OTP must be numeric.")
        return value
    
class AccountOpenStep1Serializer(serializers.Serializer):
    full_name = serializers.CharField(max_length=150)
    email = serializers.EmailField()
    mobile_number = serializers.CharField(max_length=15)
    initial_deposit = serializers.DecimalField(max_digits=12, decimal_places=2, min_value=0)
    account_type = serializers.ChoiceField(choices=['Savings', 'FixedDeposit', 'Current'])
    current_password = serializers.CharField(write_only=True)
    # Required documents
    customer_photo = serializers.ImageField(required=True)
    aadhaar_front = serializers.FileField(required=True)
    aadhaar_back = serializers.FileField(required=True)
    pan_card = serializers.FileField(required=True)
    address_proof = serializers.FileField(required=True)
    upi_pin = serializers.CharField(min_length=4, max_length=6, write_only=True)

    def validate_upi_pin(self, value):
        if not value.isdigit():
            raise serializers.ValidationError("UPI PIN must be numeric")
        return value


class AccountOpenOTPSerializer(serializers.Serializer):
    session_token = serializers.UUIDField()
    otp = serializers.CharField(max_length=6)