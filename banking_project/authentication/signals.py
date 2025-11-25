from django.db.models.signals import post_save, post_delete
from django.dispatch import receiver
from django.contrib.auth.models import User
from .models import UserProfile
import random

# ----------------------------
# AUTO GENERATE CUSTOMER ID
# ----------------------------
def generate_customer_id():
    return f"CUST{random.randint(100000, 999999)}"

# @receiver(post_save, sender=User)
# def create_user_profile(sender, instance, created, **kwargs):
#     if created:
#         # Create profile
#         profile = UserProfile.objects.create(
#             user=instance,
#             role="user"  # default role for normal users
#         )

#         # Assign unique customer ID
#         profile.customer_id = generate_customer_id()
#         profile.save()


# ----------------------------
# DELETE USERPROFILE WHEN USER DELETED
# ----------------------------
@receiver(post_delete, sender=User)
def delete_user_profile(sender, instance, **kwargs):
    if hasattr(instance, 'userprofile'):
        instance.userprofile.delete()
