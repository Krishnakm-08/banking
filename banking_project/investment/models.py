from django.db import models
from django.conf import settings
import uuid
from django.utils import timezone
from accounts.models import Branch, Account
import uuid
from decimal import Decimal

RISK_LEVEL_CHOICES = (
    ("low", "Low"),
    ("medium", "Medium"),
    ("high", "High"),
)

STATUS_CHOICES = (
    ("active", "Active"),
    ("inactive", "Inactive"),
)


# ----------------------------------------------------
#                PRIVATE STOCK MODEL
# ----------------------------------------------------
class PrivateStock(models.Model):

    # Required fields
    privatestock_name = models.CharField(max_length=200, blank=False, null=False)
    privatestock_symbol = models.CharField(max_length=50, blank=False, null=False)
    privatestock_category = models.CharField(max_length=100, blank=False, null=False)
    privatestock_type = models.CharField(max_length=100, blank=False, null=False)

    current_market_price = models.DecimalField(max_digits=12, decimal_places=2, null=False)
    week_52_high = models.DecimalField(max_digits=12, decimal_places=2, null=False)
    week_52_low = models.DecimalField(max_digits=12, decimal_places=2, null=False)
    market_cap = models.CharField(max_length=100, blank=False, null=False)

    risk_level = models.CharField(max_length=20, choices=RISK_LEVEL_CHOICES, blank=False, null=False)

    # Optional fields
    short_summary = models.TextField(blank=True, null=True)
    detailed_summary = models.TextField(blank=True, null=True)

    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default="active")

    company_logo = models.ImageField(
        upload_to="images/investment/logos/",
        blank=True,
        null=True
    )

    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True
    )
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.stock_name



# ----------------------------------------------------
#              GOVERNMENT Stock MODEL
# ----------------------------------------------------
class GovernmentStock(models.Model):

    # Required fields
    govstock_name = models.CharField(max_length=200, blank=False, null=False)
    govstock_type = models.CharField(max_length=200, blank=False, null=False)
    govstock_code = models.CharField(max_length=30, blank=False, null=False)
    govstock_category = models.CharField(max_length=100, blank=False, null=False)

    face_value = models.DecimalField(max_digits=12, decimal_places=2, null=False)
    issue_price = models.DecimalField(max_digits=12, decimal_places=2, null=False)

    coupon_rate = models.DecimalField(max_digits=6, decimal_places=2, null=False)
    interest_payout_frequency = models.CharField(max_length=50, blank=False, null=False)
    tenure_years = models.IntegerField(null=False)
    maturity_date = models.DateField(null=False)

    minimum_investment = models.DecimalField(max_digits=12, decimal_places=2, null=False)
    maximum_investment = models.DecimalField(max_digits=12, decimal_places=2, null=False)

    risk_level = models.CharField(max_length=20, choices=RISK_LEVEL_CHOICES, blank=False, null=False)

    issuing_authority = models.CharField(max_length=200, blank=False, null=False)
    eligible_investors = models.CharField(max_length=300, blank=False, null=False)

    # Optional fields
    tax_notes = models.TextField(blank=True, null=True)
    short_description = models.TextField(blank=True, null=True)
    detailed_description = models.TextField(blank=True, null=True)

    advantages = models.JSONField(default=list)  # list of strings

    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default="active")

    company_logo = models.ImageField(
        upload_to="images/investment/gov_stock_logos/",
        blank=True,
        null=True
    )

    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True
    )
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.stock_name




INVESTMENT_TYPE_CHOICES = (
    ("lumpsum", "Lump Sum"),
    ("sip", "SIP"),
)

STATUS_CHOICES = (
    ("pending", "Pending"),        # after user creates (not OTP verified)
    ("otp_sent", "OTP Sent"),
    ("verified", "Verified"),      # OTP verified, investment completed
    ("cancelled", "Cancelled"),
)

class MutualFundInvestment(models.Model):
    # Link to user
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="mutual_investments")
    
    # Personal details (copied snapshot at time of request)
    full_name = models.CharField(max_length=150)
    email = models.EmailField()
    mobile_number = models.CharField(max_length=20)
    pan_number = models.CharField(max_length=20)

    # Fund details (single endpoint posts these)
    fund_category = models.CharField(max_length=150)
    fund_name = models.CharField(max_length=200)
    investment_type = models.CharField(max_length=20, choices=INVESTMENT_TYPE_CHOICES)
    amount = models.DecimalField(max_digits=14, decimal_places=2)  # for lump sum or monthly SIP amount
    sip_frequency = models.CharField(max_length=50, blank=True, null=True)  # e.g., monthly/quarterly
    sip_start_date = models.DateField(blank=True, null=True)
    duration_years = models.DecimalField(max_digits=5, decimal_places=2)   # years, can be integer or fractional
    expected_return_percent = models.DecimalField(max_digits=5, decimal_places=2)  # annual %
    
    # Calculated
    expected_maturity_value = models.DecimalField(max_digits=18, decimal_places=2, null=True, blank=True)

    # Confirmation fields (read-only from frontend confirm page)
    # These will be fetched (not posted) from Account model by confirm endpoint
    selected_account = models.ForeignKey('accounts.Account', on_delete=models.SET_NULL, null=True, blank=True,
                                         help_text="User's bank account used for this investment (set at confirmation).")

    # OTP flow
    otp = models.CharField(max_length=6, blank=True, null=True)  # we'll store 4-digit OTP but keep str length 6
    otp_created_at = models.DateTimeField(blank=True, null=True)
    otp_session = models.UUIDField(default=uuid.uuid4, editable=False)

    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="pending")

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    payment_status = models.CharField(
    max_length=20,
    choices=[
        ("payment_pending", "Payment Pending"),
        ("paid", "Paid"),
        ("failed", "Failed"),
    ],
    default="payment_pending"
    )

    transaction_id = models.CharField(max_length=100, null=True, blank=True)
    payment_date = models.DateTimeField(null=True, blank=True)


    def is_otp_valid(self, code, expiry_seconds=300):
        """
        Validate OTP: check match and expiry (default 5 minutes)
        """
        if not self.otp or not self.otp_created_at:
            return False
        if str(self.otp) != str(code):
            return False
        elapsed = (timezone.now() - self.otp_created_at).total_seconds()
        return elapsed <= expiry_seconds

    def __str__(self):
        return f"MutualFundInvestment #{self.id} - {self.user.email} - {self.fund_name}"
    

    # ----------------------------------------------------------------------------------------------------------------

class DematAccount(models.Model):
    STATUS_CHOICES = (
        ("pending", "Pending"),
        ("verified", "Verified"),
        ("active", "Active"),
        ("rejected", "Rejected"),
    )

    user = models.ForeignKey(settings.AUTH_USER_MODEL,
                             on_delete=models.CASCADE, related_name="demat_accounts")

    mobile_number = models.CharField(max_length=20)
    otp = models.CharField(max_length=6, null=True, blank=True)
    otp_created_at = models.DateTimeField(null=True, blank=True)

    full_name = models.CharField(max_length=150, null=True, blank=True)
    email = models.EmailField(null=True, blank=True)
    pan_number = models.CharField(max_length=20, null=True, blank=True)
    address = models.TextField(null=True, blank=True)

    bank_account_number = models.CharField(max_length=40, null=True, blank=True)
    ifsc = models.ForeignKey(Branch, on_delete=models.PROTECT, null=True, blank=True)

    account_type = models.CharField(max_length=20, choices=[
        ('Savings', 'Savings Account'),
        ('Current', 'Current Account')
    ])

    demat_id = models.CharField(max_length=20, null=True, blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="pending")

    created_at = models.DateTimeField(auto_now_add=True)

    def generate_demat_id(self):
        number = str(uuid.uuid4().int)[0:5]
        self.demat_id = f"DEMAT-{number}"

    def is_otp_valid(self, otp, expiry_seconds=300):
        if not self.otp or not self.otp_created_at:
            return False
        if str(self.otp) != str(otp):
            return False
        return (timezone.now() - self.otp_created_at).total_seconds() <= expiry_seconds

    def __str__(self):
        return f"{self.demat_id or 'No-ID'}"
    
# -------------------------------FIXED DEPOSIT------------------------------------------------
INTEREST_PAYOUT_CHOICES = (
    ("on_maturity", "On maturity"),
    ("monthly", "Monthly"),
    ("quarterly", "Quarterly"),
)

MATURITY_INSTRUCTION_CHOICES = (
    ("reinvest", "Re-Invest"),
    ("close_to_savings", "Close FD and credit to savings account"),
)

FD_STATUS = (
    ("pending", "Pending"),
    ("otp_sent", "OTP Sent"),
    ("active", "Active"),
    ("cancelled", "Cancelled"),
)
def generate_fd_reference():
    return f"FD-{uuid.uuid4().hex[:10].upper()}"


class FixedDeposit(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="fixed_deposits")
    selected_account = models.ForeignKey("accounts.Account", on_delete=models.PROTECT, related_name="fixed_deposits")

    amount = models.DecimalField(max_digits=14, decimal_places=2)
    tenure_years = models.DecimalField(max_digits=5, decimal_places=2)

    interest_payout = models.CharField(max_length=20, choices=INTEREST_PAYOUT_CHOICES, default="on_maturity")
    maturity_instruction = models.CharField(max_length=30, choices=MATURITY_INSTRUCTION_CHOICES, default="reinvest")

    interest_rate = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    maturity_amount = models.DecimalField(max_digits=18, decimal_places=2, null=True, blank=True)

    otp = models.CharField(max_length=6, blank=True, null=True)
    otp_created_at = models.DateTimeField(null=True, blank=True)

    status = models.CharField(max_length=20, choices=FD_STATUS, default="pending")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    payment_status = models.CharField(
    max_length=20,
    choices=[
        ("payment_pending", "Payment Pending"),
        ("paid", "Paid"),
        ("failed", "Failed"),
    ],
    default="payment_pending"
)

    transaction_id = models.CharField(max_length=100, null=True, blank=True)
    payment_date = models.DateTimeField(null=True, blank=True)


    fd_reference = models.CharField(
        max_length=40,
        unique=True,
        default=generate_fd_reference
    )

    def is_otp_valid(self, code, expiry_seconds=300):
        if not self.otp or not self.otp_created_at:
            return False
        if str(self.otp) != str(code):
            return False
        elapsed = (timezone.now() - self.otp_created_at).total_seconds()
        return elapsed <= expiry_seconds

    def __str__(self):
        return f"{self.fd_reference} - {self.user.email} - ₹{self.amount}"
    


class GovernmentScheme(models.Model):
    SCHEME_KEY_CHOICES = (
        ("ppf", "Public Provident Fund"),
        ("ssy", "Sukanya Samriddhi Yojana"),
        ("rbi_floating", "RBI Floating Rate Savings Bond"),
        ("nps", "National Pension System"),
        ("atal_pension", "Atal Pension Yojana"),
        ("other", "Other"),
    )
    key = models.CharField(max_length=50, choices=SCHEME_KEY_CHOICES, unique=True)
    name = models.CharField(max_length=200)
    description = models.TextField(blank=True, null=True)
    default_interest_rate = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True,
                                                help_text="Annual % used when scheme uses fixed rate")
    default_maturity_years = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    min_investment = models.DecimalField(max_digits=14, decimal_places=2, null=True, blank=True)
    max_investment = models.DecimalField(max_digits=14, decimal_places=2, null=True, blank=True)
    unique_per_user = models.BooleanField(default=False,
                                          help_text="If true, restrict user to one active investment/account in this scheme.")
    # Admin UI only; no images per your requirement
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.name} ({self.key})"


# models.py (only the updated GovernmentInvestment portion shown)

STATUS_CHOICES = (
    ("pending", "Pending"),
    ("otp_sent", "OTP Sent"),
    ("verified", "Verified"),    # OTP verified -> activated (pre-payment)
    ("active", "Active"),        # After payment completed
    ("cancelled", "Cancelled"),
)

INVESTMENT_TYPE_CHOICES = (
    ("self", "Self Deposit"),
    ("minor", "Minor Account Deposit"),
)

DEPOSIT_MODE_CHOICES = (
    ("debit_card", "Debit Card"),
    ("upi", "UPI"),
)

class GovernmentInvestment(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="gov_investments")
    scheme = models.ForeignKey(GovernmentScheme, on_delete=models.PROTECT, related_name="investments")

    # personal snapshot
    full_name = models.CharField(max_length=150)
    dob = models.DateField(null=True, blank=True)
    address = models.TextField(null=True, blank=True)
    mobile_number = models.CharField(max_length=20)
    pan_number = models.CharField(max_length=20)
    aadhar_number = models.CharField(max_length=20, null=True, blank=True)

    # bank / nominee
    selected_account = models.ForeignKey(Account, on_delete=models.PROTECT, null=True, blank=True)
    bank_account_number = models.CharField(max_length=40, null=True, blank=True)
    ifsc = models.ForeignKey(Branch, on_delete=models.PROTECT, null=True, blank=True)
    nominee_name = models.CharField(max_length=150, null=True, blank=True)
    nominee_relationship = models.CharField(max_length=80, null=True, blank=True)
    nominee_contact = models.CharField(max_length=20, null=True, blank=True)

    # investment specifics
    contribution_amount = models.DecimalField(max_digits=14, decimal_places=2, null=True, help_text="For PPF/SSY monthly or yearly contribution.")
    contribution_frequency = models.CharField(max_length=20, default="yearly", null=True, blank=True)
    duration_years = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    chosen_interest_percent = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)

    # new UI fields
    investment_type = models.CharField(max_length=10, choices=INVESTMENT_TYPE_CHOICES, default="self")
    deposit_mode = models.CharField(max_length=20, choices=DEPOSIT_MODE_CHOICES, null=True, blank=True)
    deposit_date = models.DateField(null=True, blank=True)
    auto_debit_enabled = models.BooleanField(default=False)

    # calculated fields
    expected_maturity_value = models.DecimalField(max_digits=18, decimal_places=2, null=True, blank=True)
    expected_total_contribution = models.DecimalField(max_digits=18, decimal_places=2, null=True, blank=True)
    maturity_date = models.DateField(null=True, blank=True)

    # payment tracking
    TRANSACTION_STATUS = (
        ("payment_pending", "Payment Pending"),
        ("paid", "Paid"),
        ("failed", "Failed"),
    )
    payment_status = models.CharField(max_length=20, choices=TRANSACTION_STATUS, default="payment_pending")
    transaction_id = models.CharField(max_length=64, null=True, blank=True)
    payment_amount = models.DecimalField(max_digits=14, decimal_places=2, null=True, blank=True)
    payment_date = models.DateTimeField(null=True, blank=True)

    # OTP & flow
    otp = models.CharField(max_length=6, null=True, blank=True)
    otp_created_at = models.DateTimeField(null=True, blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="pending")

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def is_otp_valid(self, code, expiry_seconds=300):
        if not self.otp or not self.otp_created_at:
            return False
        if str(self.otp) != str(code):
            return False
        return (timezone.now() - self.otp_created_at).total_seconds() <= expiry_seconds

    def __str__(self):
        return f"{self.scheme.key} inv #{self.id} - user:{self.user.email}"



class BankWallet(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    balance = models.DecimalField(max_digits=12, decimal_places=2, default=0)

    def __str__(self):
        return f"{self.user.username} Wallet - {self.balance}"


class WalletTransaction(models.Model):
    TRANSACTION_TYPES = (
        ('wallet_to_account', 'Wallet → Account Transfer'),
    )

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    wallet = models.ForeignKey(BankWallet, on_delete=models.CASCADE)
    account = models.ForeignKey(Account, on_delete=models.CASCADE)

    amount = models.DecimalField(max_digits=12, decimal_places=2)
    transaction_type = models.CharField(max_length=20, choices=TRANSACTION_TYPES)
    upi_pin = models.CharField(max_length=10)

    status = models.CharField(max_length=20, default="success")
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.id} - {self.transaction_type}"