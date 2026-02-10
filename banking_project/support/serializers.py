# support/serializers.py

from rest_framework import serializers
from .models import SupportTicket, SupportMessage
from django.conf import settings
from django.contrib.auth import get_user_model


User = get_user_model()

class SupportMessageSerializer(serializers.ModelSerializer):
    class Meta:
        model = SupportMessage
        fields = ["id", "sender_type", "body", "created_at"]


class SupportTicketListSerializer(serializers.ModelSerializer):
    class Meta:
        model = SupportTicket
        fields = ["id", "subject", "status", "created_at", "user_email"]


class SupportTicketDetailSerializer(serializers.ModelSerializer):
    messages = SupportMessageSerializer(many=True)

    class Meta:
        model = SupportTicket
        fields = ["id", "subject", "message", "status", "created_at", "messages", "user_email"]


class SupportTicketCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = SupportTicket
        fields = ["subject", "message"]


# -----------------------------ADMIN SIDE REQUEST------------------------------------------------------
class AdminSupportTicketListSerializer(serializers.ModelSerializer):
    """
    Admin list view:
    - Show ONLY ticket info + user_email
    - Do NOT include: user, last_message, messages
    """

    class Meta:
        model = SupportTicket
        fields = [
            "id",
            "subject",
            "message",
            "status",
            "created_at",
            "updated_at",
            "user_email",
        ]


# -------------------------
# ADMIN DETAIL SERIALIZER
# -------------------------
class AdminSupportTicketDetailSerializer(serializers.ModelSerializer):
    """
    Admin detail view:
    - Show ticket info
    - Show ONLY user messages
    - Do NOT show system messages
    - Do NOT show user object
    """

    messages = serializers.SerializerMethodField()

    class Meta:
        model = SupportTicket
        fields = [
            "id",
            "subject",
            "message",
            "status",
            "created_at",
            "updated_at",
            "user_email",
            "messages",
        ]

    def get_messages(self, obj):
        """
        Return ONLY messages sent by the user.
        Do NOT include system auto-messages.
        """
        queryset = obj.messages.filter(sender_type="user").order_by("created_at")
        return [
            {
                "id": msg.id,
                "body": msg.body,
                "created_at": msg.created_at,
            }
            for msg in queryset
        ]


# -------------------------
# STATUS UPDATE SERIALIZER
# -------------------------
class AdminTicketStatusUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = SupportTicket
        fields = ["status"]



# ---------------------------REPORTS AND ANALYTICS--------------------------------------------------
