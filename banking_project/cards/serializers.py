from rest_framework import serializers
from .models import CardApplication,CardCategory,Card


class CardCategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = CardCategory
        fields = ['id', 'name', 'category', 'tier', 'network', 'is_contactless']
class CardApplicationSerializer(serializers.ModelSerializer):
    
    # 1. Define the DERIVED FIELDS (These are the fields the admin sees)
    
    # Date (Formats the applied_on timestamp)
    date = serializers.DateTimeField(source='applied_on', format="%d %b %Y", read_only=True)
    
    # Customer ID (Fetches from the linked Account model)
    customer_id = serializers.CharField(source='linked_account.customer_id', read_only=True)
    
    # A/c Type (Fetches from the linked Account model)
    account_type = serializers.CharField(source='linked_account.account_type', read_only=True)
    
    # Applied For (Fetches the name from the CardCategory model)
    applied_for = serializers.CharField(source='card_category.name', read_only=True)
    
    # Action fields (Simulated icons/status)
    action_approve = serializers.SerializerMethodField()
    action_reject = serializers.SerializerMethodField()
    
    
    class Meta:
        model = CardApplication
        
        # 2. CRITICAL FIX: Only list the 7 dashboard fields + the foreign keys 
        #    and the account number that appear in the list view.
        #    Do NOT list the sensitive details (ifsc_code, id_proof, etc.) here.
        fields = [
            'id',
            'date',
            'customer_id',
            'account_number',
            'account_type',
            'applied_for',
            'action_approve',
            'action_reject',
            
            # Include the Foreign Key fields so that they can be written (POST) 
            # and read by the derived fields above.
            'card_category',
            'linked_account',
            'applied_on', 
        ]

        # 3. Explicitly tell the serializer which sensitive fields are required 
        #    for input (POST) but should NOT be included in the output (GET).
        #    This makes them 'write_only', ensuring they are ignored for the list view.
        extra_kwargs = {
            'ifsc_code': {'write_only': True},
            'account_holder_name': {'write_only': True},
            'bank_name': {'write_only': True},
            'bank_branch_name': {'write_only': True},
            'id_proof': {'write_only': True},
            'address_proof': {'write_only': True},
            'photo': {'write_only': True},
            'pan_copy': {'write_only': True},
        }

        # 4. Make all output fields read-only for the GET request
        read_only_fields = [
            'applied_on', 'date', 'applied_for', 'account_type', 
            'customer_id', 'action_approve', 'action_reject'
        ]

    def get_action_approve(self, obj):
        return True 

    def get_action_reject(self, obj):
        return True
    

    # card_app/serializers.py (Add this new Serializer)

# ... existing serializers ...

# ----------------------------------------------------------------------
# ⭐️ NEW SERIALIZER: Replace Card Dashboard List View ⭐️
# Used by the Admin to view all card applications suitable for replacement action.
# ----------------------------------------------------------------------
class ReplaceCardListSerializer(serializers.ModelSerializer):
    
    date = serializers.DateTimeField(source='applied_on', format="%d %b %Y", read_only=True)
    customer_id = serializers.CharField(source='linked_account.customer_id', read_only=True)
    account_type = serializers.CharField(source='linked_account.account_type', read_only=True)
    applied_for = serializers.CharField(source='card_category.name', read_only=True)
    
    # Action field for the button, showing 'Replace' text
    action_replace = serializers.SerializerMethodField()

    class Meta:
        model = CardApplication
        fields = [
            'id',
            'date',
            'customer_id',
            'account_number',
            'account_type',
            'applied_for',
            'action_replace',
        ]
        read_only_fields = fields

    def get_action_replace(self, obj):
        # This will render as the text "Replace" in the dashboard list
        return "Replace"
    

class CardDetailSerializer(serializers.ModelSerializer):
    
    card_type = serializers.CharField(source='card_category.category', read_only=True)
    card_number = serializers.SerializerMethodField()
    card_status = serializers.CharField(source='status', read_only=True) 
    linked_account = serializers.CharField(source='linked_account.account_number', read_only=True)
    issued_date = serializers.DateTimeField(source='issued_on', format="%d/%m/%Y", read_only=True)

    class Meta:
        model = Card 
        fields = [
            'card_type',
            'card_number',
            'card_status',
            'linked_account',
            'issued_date'
        ]

    def get_card_number(self, obj):
        full_number = obj.card_number 
        if full_number and len(full_number) >= 4:
            return f"XXXX-XXXX-XXXX-{full_number[-4:]}"
        return "N/A"


# ----------------------------------------------------------------------
# ⭐️ NEW SERIALIZER 2: Block Card Request (POST) ⭐️
# Handles input for blocking a card.
# ----------------------------------------------------------------------
class BlockCardRequestSerializer(serializers.Serializer):
    
    card_id = serializers.IntegerField() 
    reason = serializers.CharField(max_length=255) 
    block_type = serializers.CharField(max_length=10) 
    
    def validate_block_type(self, value):
        valid_types = ['Temporary', 'Permanent']
        if value not in valid_types:
            raise serializers.ValidationError("Block type must be 'Temporary' or 'Permanent'.")
        return value


# ----------------------------------------------------------------------
# ⭐️ NEW SERIALIZER 3: Replace Card Dashboard List View (GET) ⭐️
# Used by the Admin to view issued cards eligible for replacement.
# NOTE: This uses the Card model, not CardApplication, as it deals with active cards.
# ----------------------------------------------------------------------
class ReplaceCardListSerializer(serializers.ModelSerializer):
    
    # Fields pulled from related models
    date = serializers.DateTimeField(source='issued_on', format="%d %b %Y", read_only=True)
    customer_id = serializers.CharField(source='linked_account.customer_id', read_only=True)
    account_number = serializers.CharField(source='linked_account.account_number', read_only=True) # Assuming linked_account has account_number
    account_type = serializers.CharField(source='linked_account.account_type', read_only=True)
    applied_for = serializers.CharField(source='card_category.name', read_only=True)
    
    # Action field
    action_replace = serializers.SerializerMethodField()

    class Meta:
        model = Card # ⭐️ Use the ISSUED Card model ⭐️
        fields = [
            'id', # Card ID
            'date',
            'customer_id',
            'account_number',
            'account_type',
            'applied_for',
            'action_replace',
        ]
        read_only_fields = fields

    def get_action_replace(self, obj):
        # The value to display in the action column
        return "Replace"    