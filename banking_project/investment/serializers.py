from rest_framework import serializers
from .models import PrivateStock, GovernmentStock,MutualFundInvestment,DematAccount,FixedDeposit,GovernmentScheme, GovernmentInvestment,BankWallet,WalletTransaction
from accounts.models import Account,Branch
from decimal import Decimal


class PrivateStockSerializer(serializers.ModelSerializer):
    class Meta:
        model = PrivateStock
        fields = "__all__"
        read_only_fields = ("created_by", "created_at")


class GovernmentStockSerializer(serializers.ModelSerializer):
    class Meta:
        model = GovernmentStock
        fields = "__all__"
        read_only_fields = ("created_by", "created_at")


# investments/serializers.py



class MutualFundCreateSerializer(serializers.ModelSerializer):
    """
    Single endpoint POST for both personal + fund details.
    Frontend will send personal + fund details together.
    """
    class Meta:
        model = MutualFundInvestment
        fields = [
            "id",
            "full_name", "email", "mobile_number", "pan_number",
            "fund_category", "fund_name", "investment_type", "amount",
            "sip_frequency", "sip_start_date", "duration_years", "expected_return_percent",
            "expected_maturity_value",
        ]
        read_only_fields = ("expected_maturity_value", "id")

    def validate(self, data):
        # basic validation
        inv_type = data.get("investment_type")
        if inv_type not in ("lumpsum", "sip"):
            raise serializers.ValidationError({"investment_type": "Must be 'lumpsum' or 'sip'."})

        if data.get("amount") is None:
            raise serializers.ValidationError({"amount": "Amount is required."})

        return data


class MutualFundDetailSerializer(serializers.ModelSerializer):
    selected_account = serializers.SerializerMethodField()

    class Meta:
        model = MutualFundInvestment
        fields = "__all__"

    def get_selected_account(self, obj):
        if not obj.selected_account:
            return None
        acc = obj.selected_account
        return {
            "account_number": acc.account_number,
            "ifsc_code": acc.ifsc_code,
            "bank_branch": acc.branch.name if acc.branch else None,
            "account_type": acc.account_type,
            "current_balance": acc.current_balance,
        }
    
class MutualFundSummarySerializer(serializers.ModelSerializer):
    """
    Returns formatted summary exactly like UI.
    """
    fund_selected = serializers.SerializerMethodField()
    investment_type_display = serializers.SerializerMethodField()
    investment_amount = serializers.SerializerMethodField()
    duration_display = serializers.SerializerMethodField()
    expected_return_display = serializers.SerializerMethodField()
    maturity_value_display = serializers.SerializerMethodField()

    class Meta:
        model = MutualFundInvestment
        fields = [
            "fund_selected",
            "investment_type_display",
            "investment_amount",
            "duration_display",
            "expected_return_display",
            "maturity_value_display",
        ]

    def get_fund_selected(self, obj):
        return obj.fund_name

    def get_investment_type_display(self, obj):
        if obj.investment_type == "sip":
            freq = obj.sip_frequency or "Monthly"
            return f"SIP ({freq})"
        return "Lump Sum"

    def get_investment_amount(self, obj):
        return f"₹{int(obj.amount):,}"

    def get_duration_display(self, obj):
        years = float(obj.duration_years)
        if years.is_integer():
            return f"{int(years)} Years"
        return f"{years} Years"

    def get_expected_return_display(self, obj):
        return f"{obj.expected_return_percent}% p.a."

    def get_maturity_value_display(self, obj):
        value = int(obj.expected_maturity_value)
        return f"₹{value:,} (approx.)"


# class OTPVerifySerializer(serializers.Serializer):
#     investment_id = serializers.IntegerField()
#     otp = serializers.CharField(max_length=6)
# -----------------------------------------------------------------------------
class SendMobileOTPSerializer(serializers.Serializer):
    mobile_number = serializers.CharField(max_length=20)    

class VerifyMobileOTPSerializer(serializers.Serializer):
    demat_id = serializers.IntegerField()
    otp = serializers.CharField(max_length=6)

class DematPersonalDetailsSerializer(serializers.ModelSerializer):
    class Meta:
        model = DematAccount
        fields = [
            "full_name", "email", "pan_number", "address",
            "bank_account_number", "ifsc", "account_type",
        ]

class DematDetailSerializer(serializers.ModelSerializer):
    class Meta:
        model = DematAccount
        fields = "__all__"




class FDCreateSerializer(serializers.ModelSerializer):
    selected_account_id = serializers.IntegerField(write_only=True)

    class Meta:
        model = FixedDeposit
        fields = [
            "id", "selected_account_id", "amount", "tenure_years",
            "interest_payout", "maturity_instruction",
        ]
        read_only_fields = ("id",)

    def validate_selected_account_id(self, value):
        try:
            acc = Account.objects.get(id=value)
        except Account.DoesNotExist:
            raise serializers.ValidationError("Account not found.")
        return value

    def validate_amount(self, value):
        if value < Decimal("10000.00"):
            raise serializers.ValidationError("Minimum deposit ₹10,000.00")
        # Add max limit if required
        return value

    def validate_tenure_years(self, value):
        if value <= 0:
            raise serializers.ValidationError("Tenure must be > 0 years")
        return value

    def create(self, validated_data):
        acc_id = validated_data.pop("selected_account_id")
        acc = Account.objects.get(id=acc_id)
        fd = FixedDeposit.objects.create(
            user=self.context["request"].user,
            selected_account=acc,
            **validated_data
        )
        return fd

class FDConfirmSerializer(serializers.ModelSerializer):

    account_display = serializers.SerializerMethodField()

    class Meta:
        model = FixedDeposit
        fields = [
            "id", "fd_reference", "selected_account", "account_display",
            "amount", "tenure_years", "interest_payout", "maturity_instruction",
            "interest_rate", "maturity_amount",
            "status",
        ]

    

    def get_account_display(self, obj):
        acc = obj.selected_account
        if not acc:
            return None
        masked = f"Savings ****{str(acc.account_number)[-4:]}"
        return masked

class SendFDOTPSerializer(serializers.Serializer):
    fd_id = serializers.IntegerField()

class VerifyFDOTPSerializer(serializers.Serializer):
    fd_id = serializers.IntegerField()
    otp = serializers.CharField(max_length=6)

class FDPaymentSummarySerializer(serializers.ModelSerializer):
    account_display = serializers.SerializerMethodField()
    deposit_amount_display = serializers.SerializerMethodField()
    tenure_display = serializers.SerializerMethodField()
    interest_rate_display = serializers.SerializerMethodField()
    maturity_value_display = serializers.SerializerMethodField()

    class Meta:
        model = FixedDeposit
        fields = [
            "fd_reference",
            "account_display",
            "deposit_amount_display",
            "tenure_display",
            "interest_rate_display",
            "maturity_value_display",
            "status",
        ]

    def get_account_display(self, obj):
        acc = obj.selected_account
        return f"Savings ****{acc.account_number[-4:]}" if acc else None

    def get_deposit_amount_display(self, obj):
        return f"₹{int(obj.amount):,}"

    def get_tenure_display(self, obj):
        yrs = float(obj.tenure_years)
        if yrs.is_integer():
            return f"{int(yrs)} years"
        return f"{yrs} years"

    def get_interest_rate_display(self, obj):
        return f"{obj.interest_rate}% p.a."

    def get_maturity_value_display(self, obj):
        return f"₹{int(obj.maturity_amount):,}"
    

# _________________________GOVERNMENT BOND________________________________________________

class GovernmentSchemeSerializer(serializers.ModelSerializer):
    class Meta:
        model = GovernmentScheme
        fields = "__all__"



class GovernmentInvestmentProfileSerializer(serializers.ModelSerializer):
    scheme_id = serializers.IntegerField(write_only=True)

    class Meta:
        model = GovernmentInvestment
        fields = [
            "id",
            "scheme_id",

            # Personal
            "full_name", "dob", "address", "mobile_number",
            "pan_number", "aadhar_number",

            # Bank
            "bank_account_number", "ifsc",

            # Nominee
            "nominee_name", "nominee_relationship", "nominee_contact",
        ]
        read_only_fields = ("id",)

    def validate_scheme_id(self, value):
        try:
            return GovernmentScheme.objects.get(id=value)
        except GovernmentScheme.DoesNotExist:
            raise serializers.ValidationError("Invalid scheme ID")

    def create(self, validated_data):
        scheme = validated_data.pop("scheme_id")
        user = self.context["request"].user

        # Unique scheme block
        if scheme.unique_per_user:
            if GovernmentInvestment.objects.filter(
                user=user, scheme=scheme, status__in=["pending", "otp_sent", "verified"]
            ).exists():
                raise serializers.ValidationError("User already has an active application for this scheme.")

        inv = GovernmentInvestment.objects.create(
            user=user,
            scheme=scheme,
            status="pending",      # Step 1 always pending
            **validated_data
        )
        return inv



class GovernmentInvestmentSummarySerializer(serializers.ModelSerializer):
    scheme_name = serializers.SerializerMethodField()
    expected_maturity_value = serializers.DecimalField(max_digits=18, decimal_places=2, read_only=True)
    expected_total_contribution = serializers.DecimalField(max_digits=18, decimal_places=2, read_only=True)

    class Meta:
        model = GovernmentInvestment
        fields = [
            "id", "scheme_name", "full_name", "mobile_number",
            "contribution_amount", "contribution_frequency", "duration_years",
            "chosen_interest_percent", "expected_total_contribution", "expected_maturity_value", "maturity_date", "status"
        ]

    def get_scheme_name(self, obj):
        return obj.scheme.name



class GovernmentContributionCreateSerializer(serializers.Serializer):
    investment_id = serializers.IntegerField()
    contribution_amount = serializers.DecimalField(max_digits=14, decimal_places=2)
    deposit_mode = serializers.ChoiceField(choices=GovernmentInvestment.DEPOSIT_MODE_CHOICES if hasattr(GovernmentInvestment, "DEPOSIT_MODE_CHOICES") else [
        ("debit_card","Debit Card"),("upi","UPI")
    ])
    deposit_date = serializers.DateField(required=False, allow_null=True)
    auto_debit_enabled = serializers.BooleanField(default=False)
    investment_type = serializers.ChoiceField(choices=GovernmentInvestment.INVESTMENT_TYPE_CHOICES if hasattr(GovernmentInvestment, "INVESTMENT_TYPE_CHOICES") else [("self","Self"),("minor","Minor")])

    def validate_investment_id(self, value):
        try:
            inv = GovernmentInvestment.objects.get(id=value)
        except GovernmentInvestment.DoesNotExist:
            raise serializers.ValidationError("Invalid investment id")
        return inv

    def validate(self, attrs):
        inv = attrs["investment_id"]
        if inv.user != self.context["request"].user:
            raise serializers.ValidationError("Investment not found for this user")
        # require that investment has been OTP-verified before accepting payment (you can relax if desired)
        if inv.status not in ("verified",):
            raise serializers.ValidationError("Investment must be verified via OTP before making payment.")
        return attrs

class VerifyUPIPaymentSerializer(serializers.Serializer):
    investment_id = serializers.IntegerField()
    upi_pin = serializers.CharField(max_length=6, min_length=6)

    def validate_investment_id(self, value):
        try:
            inv = GovernmentInvestment.objects.get(id=value)
        except GovernmentInvestment.DoesNotExist:
            raise serializers.ValidationError("Invalid investment id")
        return inv

    def validate_upi_pin(self, value):
        if not value.isdigit() or len(value) != 6:
            raise serializers.ValidationError("UPI PIN must be exactly 6 digits")
        return value

class PaymentSummarySerializer(serializers.ModelSerializer):
    scheme_name = serializers.SerializerMethodField()

    class Meta:
        model = GovernmentInvestment
        fields = [
            "id", "scheme_name",
            "transaction_id", "payment_amount", "deposit_mode", "payment_date", "status"
        ]

    def get_scheme_name(self, obj):
        return obj.scheme.name
    

class MutualFundEditSerializer(serializers.ModelSerializer):
    class Meta:
        model = MutualFundInvestment
        fields = ['amount', 'deposit_mode', 'investment_duration', 'deposit_frequency', 'linked_bank_account', 'nominee_name']

class FixedDepositEditSerializer(serializers.ModelSerializer):
    class Meta:
        model = FixedDeposit
        fields = ['amount', 'deposit_mode', 'investment_duration', 'deposit_frequency', 'linked_bank_account', 'nominee_name']

class GovernmentInvestmentEditSerializer(serializers.ModelSerializer):
    class Meta:
        model = GovernmentInvestment
        fields = ['contribution_amount', 'deposit_mode', 'investment_duration', 'deposit_frequency', 'linked_bank_account', 'nominee_name']


class SendOTPSerializer1(serializers.Serializer):
    model_name = serializers.CharField(help_text="Model key from MODEL_MAP")
    id = serializers.IntegerField()

class VerifyOTPSerializer1(serializers.Serializer):
    model_name = serializers.CharField(help_text="Model key from MODEL_MAP")
    id = serializers.IntegerField()
    otp = serializers.CharField(max_length=6)





class AdminInvestmentSerializer(serializers.Serializer):
    investment_id = serializers.CharField()
    account_no = serializers.CharField(allow_null=True)
    plan_type = serializers.CharField()
    invested_amount = serializers.DecimalField(max_digits=12, decimal_places=2)
    status = serializers.CharField()



class WalletWithdrawSerializer(serializers.Serializer):
    account_id = serializers.IntegerField()
    amount = serializers.DecimalField(max_digits=12, decimal_places=2)
    upi_pin = serializers.CharField()

    def validate(self, data):
        user = self.context['request'].user

        # Check wallet
        try:
            wallet = BankWallet.objects.get(user=user)
        except BankWallet.DoesNotExist:
            raise serializers.ValidationError("Wallet not found")

        # Check account
        try:
            account = Account.objects.get(id=data['account_id'], user=user)
        except Account.DoesNotExist:
            raise serializers.ValidationError("Account not found")

        # Balance check
        if wallet.balance < data['amount']:
            raise serializers.ValidationError("Insufficient wallet balance")

        return data