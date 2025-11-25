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

    user = models.OneToOneField(User, on_delete=models.CASCADE)
    customer_id = models.CharField(max_length=15, unique=True, blank=True, null=True)
    full_name = models.CharField(max_length=100, null=True, blank=True)
    phone = models.CharField(max_length=15, null=True, blank=True)
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default='user')
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='active')

    otp = models.CharField(max_length=6, null=True, blank=True)
    otp_created_at = models.DateTimeField(null=True, blank=True)

    is_verified = models.BooleanField(default=False)

    pan_number = models.CharField(max_length=10, blank=True)
    aadhaar_number = models.CharField(max_length=12, blank=True)

    def generate_otp(self):
        code = str(random.randint(100000, 999999))
        self.otp = code
        self.otp_created_at = timezone.now()
        self.save()
        return code

    def save(self, *args, **kwargs):
        # AUTO GENERATE CUSTOMER ID
        if not self.customer_id:
            last_profile = UserProfile.objects.order_by('-id').first()
            if last_profile and last_profile.customer_id:
                try:
                    last_number = int(last_profile.customer_id[3:])
                except:
                    last_number = 0
            else:
                last_number = 0

            new_number = last_number + 1
            self.customer_id = f"CUS{new_number:04d}"

        super().save(*args, **kwargs)

    def __str__(self):
        return self.user.email
