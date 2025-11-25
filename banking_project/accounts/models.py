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
    customer_photo = models.ImageField(upload_to='customers/photos/')
    aadhaar_front = models.FileField(upload_to='customers/documents/')
    aadhaar_back = models.FileField(upload_to='customers/documents/')
    pan_card = models.FileField(upload_to='customers/documents/')
    address_proof = models.FileField(upload_to='customers/documents/')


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