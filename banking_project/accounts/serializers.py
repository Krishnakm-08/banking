from rest_framework import serializers
from .models import Branch, Account
from django.core.validators import FileExtensionValidator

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
            'id', 'full_name', 'customer_id', 'dob', 'mobile_number', 'address', 'email',
            'account_number', 'opening_date', 'account_type', 'opening_balance', 'current_balance', 
            'interest_rate', 'status', 'branch', 'ifsc_code', 
            'nominee_name', 'nominee_relationship', 'nominee_dob', 'nominee_contact',
            'customer_photo', 'aadhaar_front', 'aadhaar_back', 'pan_card', 'address_proof'
        ]
        read_only_fields = ('id', 'ifsc_code', 'current_balance', 'opening_date')

    def validate(self, data):
        # Validate account type choices
        if data['account_type'] not in ['Savings','FixedDeposit','Current']:
            raise serializers.ValidationError({"account_type": "Invalid account type."})
        
        # Validate account status choices
        if data['status'] not in ['Active','Frozen','Closed']:
            raise serializers.ValidationError({"status": "Invalid account status."})
        
        # Ensure all required files are uploaded
        required_files = ['customer_photo','aadhaar_front','aadhaar_back','pan_card','address_proof']
        for f in required_files:
            if not data.get(f):
                raise serializers.ValidationError({f: f"{f.replace('_',' ').title()} is required."})
        
        return data

    def create(self, validated_data):
        branch = validated_data.get('branch')
        validated_data['ifsc_code'] = branch.ifsc_code
        validated_data['current_balance'] = validated_data.get('opening_balance', 0.00)
        account = Account.objects.create(**validated_data)
        return account
