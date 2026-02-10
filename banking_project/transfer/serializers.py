# transfer/serializers.py

from rest_framework import serializers
from django.db import transaction
# IMPORTANT: Adjust this import path if your Account model is elsewhere (e.g., from accounts.models import Account)
from accounts.models import Account 
from .models import Transaction


class FundTransferSerializer(serializers.Serializer):
    """
    Serializer to handle fund transfer input validation and data.
    """
    source_account_id = serializers.IntegerField(
        help_text="The ID of the user's account to debit."
    )
    # Payee Details
    payee_account_number = serializers.CharField(max_length=15)
    payee_confirm_account_number = serializers.CharField(max_length=15)
    payee_ifsc_code = serializers.CharField(max_length=11)
    amount = serializers.DecimalField(
        max_digits=15, 
        decimal_places=2, 
        min_value=0.01
    )
    # PIN (for illustration purposes)
    upi_pin = serializers.CharField(
        max_length=6, 
        min_length=4, 
        help_text="The 4/6 digit UPI/Transaction PIN."
    )

    def validate(self, data):
        """Performs validation checks before execution."""
        # 1. Check account number confirmation
        if data['payee_account_number'] != data['payee_confirm_account_number']:
            raise serializers.ValidationError(
                {"payee_confirm_account_number": "Account numbers do not match."}
            )

        # Retrieve and check source account ownership/existence
        request = self.context.get('request')
        if not request:
            raise serializers.ValidationError("Request context is missing.")
            
        try:
            source_account = Account.objects.get(
                id=data['source_account_id'],
                user=request.user 
            )
        except Account.DoesNotExist:
            raise serializers.ValidationError(
                {"source_account_id": "Invalid source account ID or you do not own this account."}
            )

        # 2. Check source account status
        if source_account.status != 'Active':
            raise serializers.ValidationError(
                {"source_account_id": f"Source account is {source_account.status}. Funds cannot be transferred."}
            )
        
        # 3. Check sufficient balance
        if source_account.current_balance < data['amount']:
            raise serializers.ValidationError(
                {"amount": "Insufficient balance in the selected account."}
            )

        # 4. Basic PIN validation
        if not data['upi_pin'].isdigit() or len(data['upi_pin']) not in [4, 6]:
             raise serializers.ValidationError({"upi_pin": "PIN must be a 4 or 6 digit number."})

        # Attach the validated account object
        data['source_account'] = source_account
        return data
    

    # --------------------------REPORT AND ANALYTICS---------------------------------------------------------


class TransactionListSerializer(serializers.ModelSerializer):
    date = serializers.SerializerMethodField()
    from_account = serializers.SerializerMethodField()
    to_account = serializers.CharField(source='payee_account_number')
    txn_id = serializers.CharField(source='reference_id')
    type = serializers.CharField(source='transaction_type')
    status = serializers.CharField()
    amount = serializers.DecimalField(max_digits=15, decimal_places=2)

    class Meta:
        model = Transaction
        fields = [
            "date",
            "from_account",
            "to_account",
            "txn_id",
            "amount",
            "type",
            "status",
        ]

    def get_date(self, obj):
        # Return ISO date/time or formatted string per frontend needs
        return obj.timestamp.isoformat()

    def get_from_account(self, obj):
        # If you want masked format like "AC-XXXX 9876" adapt here.
        acc_no = getattr(obj.source_account, "account_number", None)
        if not acc_no:
            return None
        # Default: return as-is (you can mask here if desired)
        return acc_no