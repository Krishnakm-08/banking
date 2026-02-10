from rest_framework import serializers
from authentication.models import UserProfile # Assuming UserProfile is correctly imported

class CustomerSerializer(serializers.ModelSerializer):
    email = serializers.SerializerMethodField()
    # status field is now included in Meta.fields

    class Meta:
        model = UserProfile
        fields = [
            "id",
            "customer_id",
            "full_name",
            "phone",
            "email",
            "status", #.. <-- ADDED THIS FIELD
        ]
        read_only_fields =["customer_id","email"]

    def get_email(self, obj):
        # This assumes the User model instance is available via the 'user' relationship
        return obj.user.email