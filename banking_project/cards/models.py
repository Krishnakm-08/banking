# card_app/models.py
from django.db import models
from accounts.models import Account

class CardCategory(models.Model):
    CATEGORY_CHOICES = [
        ('debit', 'Debit Card'),
        ('credit', 'Credit Card'),
    ]

    name = models.CharField(max_length=100)            # Classic Debit Card
    card_slug = models.SlugField()         # classic-debit-card
    category = models.CharField(max_length=10, choices=CATEGORY_CHOICES)
    tier = models.CharField(max_length=50)            # Classic / Platinum / Gold
    network = models.CharField(max_length=50)         # VISA / MASTER
    is_contactless = models.BooleanField(default=False)
    key_features = models.TextField()
    description = models.TextField()
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return self.name
    
class CardApplication(models.Model):
    card_category = models.ForeignKey(CardCategory, on_delete=models.CASCADE)
    linked_account = models.ForeignKey(
        Account,
        on_delete=models.CASCADE,
        related_name='card_applications',
        null=True, 
        blank=True
    )

    account_number = models.CharField(max_length=16)
    ifsc_code = models.CharField(max_length=11)
    account_holder_name = models.CharField(max_length=100)
    bank_name = models.CharField(max_length=100)
    bank_branch_name = models.CharField(max_length=100)

    id_proof = models.FileField(upload_to="id_proof/", null=True, blank=True)
    address_proof = models.FileField(upload_to="address_proof/", null=True, blank=True)
    photo = models.ImageField(upload_to="photo/", null=True, blank=True)
    pan_copy = models.FileField(upload_to="pan_copy/", null=True, blank=True)

    applied_on = models.DateTimeField(auto_now_add=True)
    STATUS_CHOICES = (
        ('pending', 'Pending'),
        ('approved', 'Approved'),
        ('rejected', 'Rejected'),
    )

    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')

    def __str__(self):
        return f'{self.account_holder_name} - {self.card_category.name}'    
    

class Card(models.Model):
    # This model represents an actual card issued after application approval
    card_category = models.ForeignKey(CardCategory, on_delete=models.PROTECT)
    linked_account = models.ForeignKey(Account, on_delete=models.CASCADE)
    
    card_number = models.CharField(max_length=16, unique=True)
    status = models.CharField(max_length=50, default='Active') # e.g., Active, Blocked (Permanent), Blocked (Temporary)
    issued_on = models.DateTimeField(auto_now_add=True)
    expiry_date = models.DateField() 

    def __str__(self):
        return f'{self.card_number} ({self.status})'
