from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone
import random

class UserProfile(models.Model):

    ROLE_CHOICES = (
        ('admin', 'Admin'),
        ('subadmin', 'Sub Admin'),
        ('user', 'User'),
    )

    STATUS_CHOICES = (
        ('active', 'Active'),
        ('inactive', 'Inactive'),
        ('suspended', 'Suspended'),
        ('closed', 'Closed'),
        ('blocked', 'Blocked'),
    )

    APPROVAL_STATUS_CHOICES = (
        ('pending', 'Pending'),
        ('approved', 'Approved'),
        ('rejected', 'Rejected'),
    )


    user = models.OneToOneField(User, on_delete=models.CASCADE)
    customer_id = models.CharField(max_length=15, unique=True, blank=True, null=True)
    full_name = models.CharField(max_length=100, null=True, blank=True)
    phone = models.CharField(max_length=15, null=True, blank=True)
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default='user')
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='inactive')

    otp = models.CharField(max_length=6, null=True, blank=True)
    otp_created_at = models.DateTimeField(null=True, blank=True)

    is_verified = models.BooleanField(default=False)

    pan_number = models.CharField(max_length=10, blank=True)
    aadhaar_number = models.CharField(max_length=12, blank=True)
    department = models.CharField(max_length=100, blank=True, null=True)
    otp_verified_for_reset = models.BooleanField(default=False)
    subadmin_approval_status = models.CharField(
    max_length=10,
    choices=APPROVAL_STATUS_CHOICES,
    default='pending'
)


    def generate_otp(self):
        code = str(random.randint(100000, 999999))
        self.otp = code
        self.otp_created_at = timezone.now()
        self.save()
        return code

    def save(self, *args, **kwargs):
    # DO NOT generate customer_id here
       super().save(*args, **kwargs)


    def __str__(self):
        return self.user.email
