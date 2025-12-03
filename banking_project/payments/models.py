from django.db import models
from django.conf import settings
from django.utils.translation import gettext_lazy as _
import uuid


# Get the User model defined in settings (usually django.contrib.auth.User)
User = settings.AUTH_USER_MODEL

# Define common payment types based on your list
PAYMENT_TYPE_CHOICES = (
    ('BILLS', 'Pay bills'),
    ('RECHARGE', 'Recharge'),
    ('UPI_QR', 'UPI/QR pay'),
    ('CC_BILL', 'Credit card bills'),
)

class Biller(models.Model):
    """
    Represents a company or service (e.g., Electricity board, Telecom provider)
    that a user can pay. Used to populate the 'Provider' dropdown.
    """
    name = models.CharField(max_length=100, unique=True)
    category = models.CharField(max_length=50) # e.g., 'Electricity', 'Water', 'Mobile'
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return f"{self.name} ({self.category})"

class PaymentTransaction(models.Model):
    """
    Records a successful bill payment or transaction.
    """
    # Links to the User model, which is managed by your separate auth system
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='transactions')
    
    # Details of the payment
    payment_type = models.CharField(max_length=20, choices=PAYMENT_TYPE_CHOICES)
    biller = models.ForeignKey(Biller, on_delete=models.SET_NULL, null=True, blank=True)
    account_number = models.CharField(max_length=50)
    bill_amount = models.DecimalField(max_digits=10, decimal_places=2)
    
    # Status and timestamps
    transaction_id = models.UUIDField(unique=True)
    status = models.CharField(max_length=20, default='PENDING') # 'SUCCESS', 'FAILED', 'PENDING'
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"Txn {self.transaction_id} by {self.user.username} for {self.bill_amount}"
    

RECHARGE_TYPE_CHOICES = (
    ('MOBILE', 'Mobile Prepaid'),
    ('DTH', 'DTH'),
    ('DATA_CARD', 'Data Card'),
)

# Plan Categories (Top Up, Full Talktime, etc.)
PLAN_CATEGORY_CHOICES = (
    ('TOPUP', 'Top Up/'),
    ('FULL_TALKTIME', 'Full talktime/'),
    ('ADD_ON_DATA', 'Add on data/'),
    ('UNLIMITED', 'Unlimited/'),
)

# Operators (Airtel, Jio, Vi, BSNL, etc.) - This list would be extensive in production.
OPERATOR_CHOICES = (
    ('AIRTEL', 'Airtel'),
    ('JIO', 'Jio'),
    ('VI', 'Vi (Vodafone Idea)'),
    ('BSNL', 'BSNL'),
    ('TATA_SKY', 'Tata Sky'),
    ('DISH_TV', 'Dish TV'),
)

# Circle/Region (States/Regions) - This list would also be extensive.
CIRCLE_CHOICES = (
    ('MH', 'Maharashtra'),
    ('DL', 'Delhi'),
    ('KA', 'Karnataka'),
    ('TN', 'Tamil Nadu'),
    ('GJ', 'Gujarat'),
)

# --- Recharge-Specific Models ---

class RechargePlan(models.Model):
    """
    Stores details for various recharge plans offered by operators.
    This replaces a separate table for dropdown choices for the plan categories.
    """
    operator = models.CharField(_("Operator"), max_length=50, choices=OPERATOR_CHOICES)
    recharge_type = models.CharField(_("Recharge Type"), max_length=20, choices=RECHARGE_TYPE_CHOICES)
    circle = models.CharField(_("Circle/Region"), max_length=20, choices=CIRCLE_CHOICES)
    
    # Plan Details (Matching the structure in the screenshots)
    amount = models.DecimalField(_("Amount (₹)"), max_digits=10, decimal_places=2)
    validity_days = models.IntegerField(_("Validity (Days)"))
    data_gb_per_day = models.DecimalField(_("Data (GB/day)"), max_digits=4, decimal_places=2, null=True, blank=True)
    description = models.TextField(_("Description"), blank=True)
    plan_category = models.CharField(_("Plan Category"), max_length=50, choices=PLAN_CATEGORY_CHOICES, default='UNLIMITED')

    def __str__(self):
        return f"{self.operator} - {self.recharge_type} - ₹{self.amount}"

    class Meta:
        # A plan is unique for a given operator, type, circle, and amount
        unique_together = ('operator', 'recharge_type', 'circle', 'amount')
        ordering = ['amount']

class RechargeTransaction(models.Model):
    """
    Records a successful recharge transaction.
    """
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='recharges')
    recharge_plan = models.ForeignKey(RechargePlan, on_delete=models.SET_NULL, null=True, blank=True)
    
    # Details from the form
    subscriber_id = models.CharField(max_length=50)
    transaction_amount = models.DecimalField(max_digits=10, decimal_places=2)
    
    # Status and timestamps
    transaction_id = models.UUIDField(unique=True)
    status = models.CharField(max_length=20, default='PENDING') # 'SUCCESS', 'FAILED', 'PENDING'
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Recharge {self.transaction_id} for {self.subscriber_id}"
    
class UpiTransaction(models.Model):
    """
    Records a transaction initiated via UPI ID or QR Code scan.
    """
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='upi_payments')
    
    # Payment details
    transaction_amount = models.DecimalField(_("Amount (₹)"), max_digits=10, decimal_places=2)
    from_account_id = models.CharField(_("Source Account ID"), max_length=50)

    # Recipient details
    recipient_vpa = models.CharField(_("Recipient VPA"), max_length=100, blank=True, null=True, help_text="Virtual Payment Address")
    recipient_name = models.CharField(_("Recipient Name"), max_length=100, blank=True, null=True)
    qr_data = models.TextField(_("QR Data"), blank=True, null=True, help_text="Raw data parsed from QR code (if applicable)")

    # Status and timestamps
    transaction_id = models.UUIDField(unique=True)
    status = models.CharField(max_length=20, default='PENDING') # 'SUCCESS', 'FAILED', 'PENDING'
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"UPI Pay {self.transaction_id} to {self.recipient_vpa or self.recipient_name or 'QR Target'}"
    
# --- NEW: Credit Card Models ---

class SavedCreditCard(models.Model):
    """
    Stores masked credit card details for a user to quickly pay bills.
    CVV is NOT stored (it must be provided at the time of transaction).
    """
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='saved_cards')
    
    # Card details (stored securely and masked)
    card_holder_name = models.CharField(_("Card Holder Name"), max_length=100)
    # Storing only the last 4 digits for display purposes
    masked_card_number = models.CharField(_("Masked Card Number"), max_length=4) 
    card_network = models.CharField(_("Card Network"), max_length=20, null=True, blank=True) # e.g., VISA, Mastercard
    
    # Expiry Month/Year (stored as strings to avoid date conversion issues)
    expiry_month = models.CharField(_("Valid Through Month"), max_length=2)
    expiry_year = models.CharField(_("Valid Through Year"), max_length=4) 

    is_active = models.BooleanField(default=True)
    added_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Card ending in {self.masked_card_number} ({self.card_holder_name})"

    class Meta:
        # A user can only save the same card once (based on last 4 digits and user)
        unique_together = ('user', 'masked_card_number')


class CreditCardTransaction(models.Model):
    """
    Records a credit card bill payment transaction.
    """
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='cc_bill_payments')
    
    # Reference to a saved card (optional, if the user chose a saved card)
    saved_card = models.ForeignKey(SavedCreditCard, on_delete=models.SET_NULL, null=True, blank=True)
    
    # Payment details
    transaction_amount = models.DecimalField(_("Amount to Pay"), max_digits=10, decimal_places=2)
    
    # The full card number used for this transaction (NOT stored in production DB, 
    # but included here to represent the data passed to the gateway)
    full_card_number_sent = models.CharField(_("Full Card Number (Input)"), max_length=16) 

    # Status and timestamps
    transaction_id = models.UUIDField(unique=True, default=uuid.uuid4) # Use default UUID
    status = models.CharField(max_length=20, default='PENDING') # 'SUCCESS', 'FAILED', 'PENDING'
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"CC Bill Pay {self.transaction_id} for ₹{self.transaction_amount}"

    class Meta:
        ordering = ['-created_at']    

class Payment(models.Model):
    STATUS_CHOICES = (
        ("pending", "Pending"),
        ("paid", "Paid"),
        ("failed", "Failed"),
    )

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)

    payment_intent_id = models.CharField(max_length=100)   # Stripe PaymentIntent ID
    amount = models.DecimalField(max_digits=14, decimal_places=2)

    # IMPORTANT (Routing Logic)
    app_name = models.CharField(max_length=50)             # investment / accounts / transfer / payment
    object_type = models.CharField(max_length=50)          # mutualfund / fixeddeposit / govbond / deposit / transaction / upi etc.
    object_id = models.IntegerField()                      # ID from the target table

    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="pending")

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Payment {self.id} - {self.status}"