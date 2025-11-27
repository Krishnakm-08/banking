from rest_framework import serializers
from .models import CardApplication

class CardApplicationSerializer(serializers.ModelSerializer):

    class Meta:
        model = CardApplication
        fields = [
            # Card Type selection
            'card_type',

            # Bank Account Details
            'account_number',
            'ifsc_code',
            'account_holder_name',
            'bank_name',
            'bank_branch_name',

            # Actual File Uploads
            'id_proof',
            'address_proof',
            'photo',
            'pan_copy',
        ]

        read_only_fields = ['applied_on']
