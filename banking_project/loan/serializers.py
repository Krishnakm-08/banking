from decimal import Decimal
from rest_framework import serializers
from accounts.models import Branch  
from django.utils import timezone
from .models import LoanApplication, LoanProduct
from rest_framework.exceptions import ValidationError # Import this


from .constants import (
    LOAN_TYPES,
    GLOBAL_LOAN_MIN, GLOBAL_LOAN_MAX,
    GLOBAL_INTEREST_MIN, GLOBAL_INTEREST_MAX,
    GLOBAL_TENURE_MIN, GLOBAL_TENURE_MAX
)
from .models import EMICalculation





class LoanProductSerializer(serializers.ModelSerializer):
    class Meta:
        model = LoanProduct
        fields = "__all__"


class LoanApplicationSerializer(serializers.ModelSerializer):
    # 1. INPUT FIELD (Write-Only): Accepts the IFSC code string from the user.
    #    The field name MUST be 'ifsc' to match the model field for the validate_ifsc method to work correctly.
    #    The redundant source='ifsc' is REMOVED to fix the AssertionError.
    ifsc = serializers.CharField(write_only=True)
    
    # 2. OUTPUT FIELDS (Read-Only): Used for GET responses to show details, not just the ID.
    ifsc_code_display = serializers.SerializerMethodField()
    branch_name_display = serializers.SerializerMethodField()

    loan_product = serializers.PrimaryKeyRelatedField(
        queryset=LoanProduct.objects.filter(status=True)
    )

    class Meta:
        model = LoanApplication
        fields = [
            "id","application_id", "user", "applicant_full_name", "date_of_birth", "gender", 
            "marital_status", "nationality", "mobile_number", "email", 
            "pan_or_aadhaar", "current_address", "permanent_address", 
            "occupation_type", "company_name", "job_title", "work_experience", 
            "monthly_income", "annual_income", "office_address", "loan_product", 
            "loan_amount_required", "repay_months", "purpose", 
            "preferred_emi_date", "bank_name", "account_holder_name", 
            "account_number", 
            "ifsc", # This is now the CharField input during POST
            "ifsc_code_display", 
            "branch_name_display",
            "id_proof", "address_proof", "income_proof", "photo", 
            "accepted_terms", "status", "admin_notes", "created_at", "updated_at",
        ]
        read_only_fields = ["id","application_id", "user", "status", "admin_notes", "created_at", "updated_at"]

    # 3. CUSTOM VALIDATION (The "Fetch" Logic)
    def validate_ifsc(self, value):
        """
        Fetches the Branch object from the database using the submitted IFSC code string.
        """
        try:
            # Look up the Branch using the submitted value
            branch = Branch.objects.get(ifsc_code__iexact=value)
        except Branch.DoesNotExist:
            raise ValidationError(f"Invalid IFSC code '{value}'. Branch not found.")
        
        # Returns the Branch object. DRF automatically saves this object to the 'ifsc' FK field.
        return branch

    # 4. GET RESPONSE METHODS
    def get_ifsc_code_display(self, obj):
        """Displays the IFSC code string for the GET response."""
        # Use obj.ifsc.ifsc_code because obj.ifsc is the Branch object
        return obj.ifsc.ifsc_code if obj.ifsc else None
        
    def get_branch_name_display(self, obj):
        """Displays the Branch name for the GET response."""
        return obj.ifsc.name if obj.ifsc else None


    def validate(self, data):
        # ... (Your existing validation logic for accepted_terms, dates, loan product, etc., remains here) ...
        if not data.get("accepted_terms"):
             raise serializers.ValidationError({"accepted_terms": "You must accept the loan terms/conditions."})
        
        # preferred_emi_date must be future date
        preferred = data.get("preferred_emi_date")
        if not preferred:
            raise serializers.ValidationError({"preferred_emi_date": "Preferred EMI date is required."})
        if preferred <= timezone.now().date():
            raise serializers.ValidationError({"preferred_emi_date": "Preferred EMI date must be a future date."})

        # Loan product must be active 
        loan_product = data.get("loan_product")
        if not loan_product or not loan_product.status:
            raise serializers.ValidationError({"loan_product": "Selected loan product is not available."})
            
        # Loan amount within min/max
        amount = data.get("loan_amount_required")
        if amount is None:
            raise serializers.ValidationError({"loan_amount_required": "Loan amount required."})
        if amount < loan_product.min_amount or amount > loan_product.max_amount:
            raise serializers.ValidationError({
                "loan_amount_required": f"Loan amount must be between {loan_product.min_amount} and {loan_product.max_amount}."
            })

        # repay_months check
        repay_months = data.get("repay_months")
        if repay_months is None or repay_months <= 0:
            raise serializers.ValidationError({"repay_months": "Repay months must be a positive integer."})
        max_months = loan_product.tenure_years * 12 if loan_product.tenure_years else None
        if max_months and repay_months > max_months:
            raise serializers.ValidationError({"repay_months": f"Repayment months cannot exceed {max_months} (product tenure)."})

        # All document fields must be present
        for doc_field in ("id_proof", "address_proof", "income_proof", "photo"):
            if not self.initial_data.get(doc_field) and not data.get(doc_field):
                raise serializers.ValidationError({doc_field: "This document is required."})

        return data

    def create(self, validated_data):
        # validated_data['ifsc'] now contains the Branch object returned by validate_ifsc.
        return LoanApplication.objects.create(**validated_data)
    

class LoanApplicationAdminListSerializer(serializers.ModelSerializer):
    loan_type = serializers.CharField(source="loan_product.name", read_only=True)
    masked_account_number = serializers.SerializerMethodField()
    tenure = serializers.SerializerMethodField()

    class Meta:
        model = LoanApplication
        fields = [
            "application_id",
            "masked_account_number",
            "loan_type",
            "loan_amount_required",
            "tenure",
            "status"
        ]

    def get_masked_account_number(self, obj):
        # show last 4 digits only
        number = obj.account_number
        if not number:
            return None
        return f"xxx-xxx-xxx-{number[-4:]}"

    def get_tenure(self, obj):
        if not obj.repay_months:
            return None
        years = obj.repay_months // 12
        return f"{years} Year"
    

class CalculateEMISerializer(serializers.Serializer):

    loan_type = serializers.ChoiceField(choices=[lt[0] for lt in LOAN_TYPES])
    loan_amount = serializers.DecimalField(max_digits=15, decimal_places=2)
    interest_rate = serializers.DecimalField(max_digits=5, decimal_places=2)
    tenure_years = serializers.DecimalField(max_digits=5, decimal_places=2)
    save = serializers.BooleanField(default=False)

    def validate(self, data):
        amount = data["loan_amount"]
        rate = data["interest_rate"]
        tenure = data["tenure_years"]

        # 1️⃣ Validate loan amount (0 - 5 crore)
        if not (GLOBAL_LOAN_MIN <= amount <= GLOBAL_LOAN_MAX):
            raise serializers.ValidationError(
                f"Loan amount must be between {GLOBAL_LOAN_MIN} and {GLOBAL_LOAN_MAX}"
            )

        # 2️⃣ Validate interest rate (0% - 11%)
        if not (GLOBAL_INTEREST_MIN <= rate <= GLOBAL_INTEREST_MAX):
            raise serializers.ValidationError(
                f"Interest rate must be between {GLOBAL_INTEREST_MIN}% and {GLOBAL_INTEREST_MAX}%"
            )

        # 3️⃣ Validate tenure (1 - 30 years)
        if not (GLOBAL_TENURE_MIN <= tenure <= GLOBAL_TENURE_MAX):
            raise serializers.ValidationError(
                f"Tenure must be between {GLOBAL_TENURE_MIN} and {GLOBAL_TENURE_MAX} years"
            )

        return data

    # 4️⃣ EMI Calculation Logic
    def compute_emi(self, loan_amount, annual_rate_percent, tenure_years):
        r = Decimal(annual_rate_percent) / Decimal(12 * 100)   # monthly interest rate
        n = tenure_years * 12                                   # number of months

        if r == 0:
            emi = loan_amount / n
        else:
            emi = loan_amount * (r * (1 + r) ** n) / ((1 + r) ** n - 1)

        total_payable = emi * n
        total_interest = total_payable - loan_amount

        return {
            "monthly_emi": round(emi, 2),
            "total_interest": round(total_interest, 2),
            "total_payable": round(total_payable, 2),
            "principal_amount": loan_amount,
        }


class EMICalculationSerializer(serializers.ModelSerializer):
    class Meta:
        model = EMICalculation
        fields = "__all__"