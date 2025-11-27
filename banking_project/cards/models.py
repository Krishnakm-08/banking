# card_app/models.py
from django.db import models

class CardApplication(models.Model):
    # Field Choices for all 12 card types
    CARD_TYPE_CHOICES = [
        # Debit Cards
        ('classic_debit', 'Classic Debit Card'),
        ('platinum_debit', 'Platinum Debit Card'),
        ('gold_debit', 'Gold Debit Card'),
        ('contactless_debit', 'Contactless Debit Card'),
        ('international_debit', 'International Debit Card'),
        ('virtual_debit', 'Virtual Debit Card'),
        # Credit Cards
        ('classic_credit', 'Classic Credit Card'),
        ('platinum_credit', 'Platinum Credit Card'),
        ('gold_credit', 'Gold Credit Card'),
        ('elite_credit', 'Elite Credit Card'),
        ('business_credit', 'Business Credit Card'),
        ('secured_credit', 'Secured Credit Card'),
    ]
    
    # --- Application Details ---
    card_type = models.CharField(
        max_length=50, 
        choices=CARD_TYPE_CHOICES,
        help_text="The specific card type the user is applying for (slug)."
    )

    # --- Bank Account Details ---
    account_number = models.CharField(max_length=20, verbose_name="A/C No.")
    ifsc_code = models.CharField(max_length=15, verbose_name="IFSC code")
    account_holder_name = models.CharField(max_length=100)
    bank_name = models.CharField(max_length=100)
    bank_branch_name = models.CharField(max_length=100)
    
    # --- Document Upload Flags ---
    # In a real-world scenario, you would use FileField for actual uploads.
    # Here, we use BooleanField to represent confirmation of upload.
    id_proof = models.FileField(upload_to='card_uploads/id_proof/', null=True, blank=True)
    address_proof = models.FileField(upload_to='card_uploads/address_proof/', null=True, blank=True)
    photo = models.ImageField(upload_to='card_uploads/photos/', null=True, blank=True)
    pan_copy = models.FileField(upload_to='card_uploads/pan/', null=True, blank=True)

    # --- Metadata ---
    applied_on = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Application for {self.get_card_type_display()} by {self.account_holder_name}"