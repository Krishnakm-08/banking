
from django.db import models
from accounts.models import Branch
from django.conf import settings
from django.utils import timezone
from django.conf import settings
from .constants import LOAN_TYPES


User = settings.AUTH_USER_MODEL

class LoanProduct(models.Model):
    loan_name = models.CharField(max_length=255)
    loan_category = models.CharField(max_length=100)

    min_amount = models.DecimalField(max_digits=12, decimal_places=2)
    max_amount = models.DecimalField(max_digits=12, decimal_places=2)

    interest_rate = models.DecimalField(max_digits=5, decimal_places=2)
    tenure_years = models.IntegerField()
    processing_fee_percent = models.DecimalField(max_digits=5, decimal_places=2)

    short_eligibility = models.TextField()
    full_eligibility = models.TextField()

    status = models.BooleanField(default=True)
    cover_image = models.ImageField(upload_to="images/loan_covers/", blank=True, null=True)

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.loan_name
    

    
class LoanApplication(models.Model):
    STATUS_CHOICES = (
        ("pending", "Pending"),
        ("approved", "Approved"),
        ("rejected", "Rejected"),
    )

    # Link to the authenticated user
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="loan_applications")
    application_id = models.CharField(max_length=20, unique=True, blank=True)
    # Personal information (all required)
    applicant_full_name = models.CharField(max_length=255)
    date_of_birth = models.DateField()
    gender = models.CharField(max_length=50)
    marital_status = models.CharField(max_length=50)
    nationality = models.CharField(max_length=100)
    mobile_number = models.CharField(max_length=20)
    email = models.EmailField()

    pan_or_aadhaar = models.CharField(max_length=30)

    current_address = models.TextField()
    permanent_address = models.TextField()

    # Employment / income
    occupation_type = models.CharField(max_length=100)
    company_name = models.CharField(max_length=255)
    job_title = models.CharField(max_length=255)
    work_experience = models.CharField(max_length=100)
    monthly_income = models.DecimalField(max_digits=12, decimal_places=2)
    annual_income = models.DecimalField(max_digits=12, decimal_places=2)
    office_address = models.TextField()

    # Loan details
    loan_product = models.ForeignKey(LoanProduct, on_delete=models.PROTECT, related_name="applications")
    loan_amount_required = models.DecimalField(max_digits=12, decimal_places=2)
    repay_months = models.IntegerField()
    purpose = models.TextField()
    preferred_emi_date = models.DateField()

    # Bank account details (IFSC must reference Branch)
    bank_name = models.CharField(max_length=255)
    account_holder_name = models.CharField(max_length=255)
    account_number = models.CharField(max_length=40)

    ifsc = models.ForeignKey(Branch, on_delete=models.PROTECT, related_name="loan_applications")

    # Documents — separate image fields
    id_proof = models.ImageField(upload_to="images/loan_docs/id_proofs/")
    address_proof = models.ImageField(upload_to="images/loan_docs/address_proofs/")
    income_proof = models.ImageField(upload_to="images/loan_docs/income_proofs/")
    photo = models.ImageField(upload_to="images/loan_docs/photos/")

    # Acceptance of admin conditions (must be true)
    accepted_terms = models.BooleanField(default=False)

    # Application meta
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="pending")
    admin_notes = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)



    
    def save(self, *args, **kwargs):
        # Auto-generate application ID only once
        if not self.application_id:
            last_app = LoanApplication.objects.order_by('-id').first()
            if last_app and last_app.application_id:
                last_num = int(last_app.application_id.replace("LA", ""))
            else:
                last_num = 0

            new_id = last_num + 1
            self.application_id = f"LA{new_id:05d}"   # Example: LA00001

        super().save(*args, **kwargs)



    def __str__(self):
        return f"{self.user.email} - {self.loan_product.loan_name} ({self.status})"
    

    
class EMICalculation(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    loan_type = models.CharField(max_length=20, choices=LOAN_TYPES)

    loan_amount = models.DecimalField(max_digits=15, decimal_places=2)
    interest_rate = models.DecimalField(max_digits=5, decimal_places=2)
    tenure_years = models.DecimalField(max_digits=5, decimal_places=2)

    monthly_emi = models.DecimalField(max_digits=12, decimal_places=2)
    total_interest = models.DecimalField(max_digits=12, decimal_places=2)
    total_payable = models.DecimalField(max_digits=12, decimal_places=2)
    principal_amount = models.DecimalField(max_digits=12, decimal_places=2)

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.user} - {self.loan_type}"