# support/models.py

from django.db import models
from django.conf import settings

STATUS_CHOICES = (
    ("pending", "Pending"),
    ("solved", "Solved"),
)

SENDER_CHOICES = (
    ("user", "User"),
    ("system", "System"),
)

class SupportTicket(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="support_tickets"
    )
    user_email = models.EmailField() 
    subject = models.CharField(max_length=255, blank=True, null=True)
    message = models.TextField()     # The initial user message
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="pending")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Ticket {self.id} - {self.user.email}"


class SupportMessage(models.Model):
    ticket = models.ForeignKey(
        SupportTicket,
        on_delete=models.CASCADE,
        related_name="messages"
    )
    sender_type = models.CharField(max_length=20, choices=SENDER_CHOICES)
    body = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.sender_type} message for Ticket {self.ticket.id}"


# ---------------------------------REPORT AND ANALYTICS---------------------------------------------------------


