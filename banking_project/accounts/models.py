from django.db import models
from django.conf import settings
from django.core.validators import MinValueValidator


# Get the custom User model defined in settings.AUTH_USER_MODEL
# This assumes you have defined a custom user model in your project settings.
User = settings.AUTH_USER_MODEL 

# Define Account Type Choices based on your UI screenshot
ACCOUNT_TYPES = (
    ('Savings', 'Savings Account'),
    ('FixedDeposit', 'Fixed Deposit Account'),
    ('Current', 'Current Account'),
)

# Define Account Status Choices based on your UI screenshot
ACCOUNT_STATUSES = (
    ('Active', 'Active'),
    ('Frozen', 'Frozen'),
    ('Closed', 'Closed'),
)

class Branch(models.Model):
    """
    Model to store Bank Branches and their corresponding IFSC Codes (the source data).
    Admin must populate this table first.
    """
    name = models.CharField(max_length=100, unique=True, help_text="The common name of the branch (e.g., 'Mumbai Main Branch').")
    ifsc_code = models.CharField(max_length=11, unique=True, help_text="The 11-character IFSC code for the branch.")
    address = models.CharField(max_length=255, blank=True, null=True)

    class Meta:
        verbose_name_plural = "Branches"
        ordering = ['name']

    def __str__(self):
        return f"{self.name} ({self.ifsc_code})"


class Account(models.Model):
    """
    Model to store Bank Account details, referencing the Branch model.
    """
    # Customer Information (Implied from Screenshot 173647)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='bank_accounts', 
                             help_text="The customer linked to this account.")
    
    # Account Setup Fields (from Screenshot 173710)
    account_number = models.CharField(max_length=15, unique=True)
    opening_date = models.DateField(auto_now_add=True)
    account_type = models.CharField(max_length=20, choices=ACCOUNT_TYPES, default='Savings')
    
    # Link to the Branch model (Admin selects this in the form)
    branch = models.ForeignKey(Branch, on_delete=models.PROTECT, related_name='accounts', 
                               help_text="The branch this account belongs to.")
    
    # IFSC code field is populated automatically and NOT editable by the Admin 
    # (editable=False hides it from the default form, but we make it readonly 
    # explicitly in admin.py to ensure visibility/readability).
    ifsc_code = models.CharField(max_length=11, editable=False, 
                                 help_text="IFSC Code is automatically populated from the selected Branch.")
                                 
    opening_balance = models.DecimalField(
        max_digits=15, 
        decimal_places=2, 
        default=0.00,
        validators=[MinValueValidator(0)],
        help_text="Minimum opening balance for the account."
    )
    current_balance = models.DecimalField(max_digits=15, decimal_places=2, default=0.00)
    interest_rate = models.DecimalField(max_digits=5, decimal_places=2, help_text="Annual interest rate (%)")
    status = models.CharField(max_length=10, choices=ACCOUNT_STATUSES, default='Active')

    # Nominee Details Fields (from Screenshot 173730)
    nominee_name = models.CharField(max_length=100, blank=True, null=True)
    nominee_relationship = models.CharField(max_length=50, blank=True, null=True)
    nominee_dob = models.DateField(blank=True, null=True)
    nominee_contact = models.CharField(max_length=15, blank=True, null=True)


    # Customer info
    full_name = models.CharField(max_length=150)
    customer_id = models.CharField(max_length=15)  # could be auto-populated from UserProfile
    dob = models.DateField()
    mobile_number = models.CharField(max_length=15)
    address = models.TextField()
    email = models.EmailField()

# Document uploads
    customer_photo = models.ImageField(upload_to='images/customers/photos/')
    aadhaar_front = models.FileField(upload_to='images/customers/documents/')
    aadhaar_back = models.FileField(upload_to='images/customers/documents/')
    pan_card = models.FileField(upload_to='images/customers/documents/')
    address_proof = models.FileField(upload_to='images/customers/documents/')
    upi_pin = models.CharField(max_length=6, null=True, blank=True)



    class Meta:
        verbose_name = "Bank Account"
        verbose_name_plural = "Bank Accounts"

    def __str__(self):
        return f"{self.account_number} - {self.user.email}"
        
    def save(self, *args, **kwargs):
        """
        Custom save method to automatically fetch and set the IFSC code 
        from the related Branch object before the Account is saved to the database.
        """
        # Ensure the branch is selected and the IFSC is not already set (or needs updating)
        if self.branch:
            # Look up the IFSC from the related Branch object
            self.ifsc_code = self.branch.ifsc_code
        
        # Call the original save method
        super().save(*args, **kwargs)

class Deposit(models.Model):
    METHOD_CHOICES = (
        ('UPI', 'UPI'),
        ('Debit Card', 'Debit Card'),
        ('Net Banking', 'Net Banking'),
    )

    STATUS_CHOICES = (
        ('Pending', 'Pending'),
        ('OTP Verified', 'OTP Verified'),
        ('Completed', 'Completed'),
        ('Failed', 'Failed'),
    )

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='deposits'
    )

    account = models.ForeignKey(
        Account,
        on_delete=models.CASCADE,
        related_name='deposits'
    )

    method = models.CharField(max_length=20, choices=METHOD_CHOICES)
    amount = models.DecimalField(max_digits=15, decimal_places=2)

    # UPI (optional)
    upi_id = models.CharField(max_length=50, blank=True, null=True)

    # Debit Card (optional)
    card_number = models.CharField(max_length=16, blank=True, null=True)
    expiry_date = models.CharField(max_length=5, blank=True, null=True)  # MM/YY
    cvv = models.CharField(max_length=4, blank=True, null=True)
    cardholder_name = models.CharField(max_length=150, blank=True, null=True)

    # Net banking (optional)
    bank_name = models.CharField(max_length=150, blank=True, null=True)

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='Pending'
    )

    created_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(blank=True, null=True)

    # For OTP reference (stored server-side)
    session_token = models.UUIDField(null=True, blank=True)

    def __str__(self):
        return f"Deposit {self.amount} to {self.account.account_number} ({self.method})"   
    

    


class AccountOpeningApplication(models.Model):

    ACCOUNT_TYPES = (
        ('Savings', 'Savings Account'),
        ('Current', 'Current Account'),
        ('FixedDeposit', 'Fixed Deposit'),
    )

    STATUS_CHOICES = (
        ('Pending', 'Pending Verification'),
        ('Verified', 'Verified'),
        ('Rejected', 'Rejected'),
        ('Completed', 'Completed'),  # after creating real Account
    )

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="account_applications")

    # personal details
    full_name = models.CharField(max_length=150)
    
    mobile_number = models.CharField(max_length=15)
    email = models.EmailField()
    address = models.TextField()

    # account selection
    upi_pin = models.CharField(max_length=6)


    account_type = models.CharField(max_length=20, choices=ACCOUNT_TYPES)
    initial_deposit = models.DecimalField(max_digits=12, decimal_places=2, default=0)

    # document uploads
    customer_photo = models.ImageField(upload_to="images/account_opening/photos/", null=True, blank=True)
    aadhaar_front = models.FileField(upload_to="images/account_opening/aadhaar_front/", null=True, blank=True)
    aadhaar_back = models.FileField(upload_to="images/account_opening/aadhaar_back/", null=True, blank=True)
    pan_card = models.FileField(upload_to="images/account_opening/pan/", null=True, blank=True)
    address_proof = models.FileField(upload_to="images/account_opening/address_proof/", null=True, blank=True)

    # process metadata
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='Pending')

    # OTP fields
    session_token = models.CharField(max_length=100, null=True, blank=True)
    otp = models.CharField(max_length=6, null=True, blank=True)
    otp_created_at = models.DateTimeField(null=True, blank=True)

    applied_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Application #{self.id} - {self.full_name} ({self.status})"





