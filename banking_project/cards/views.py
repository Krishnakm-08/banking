# card_app/views.py
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from .serializers import CardApplicationSerializer

# --- Card Data Definition ---
# This dictionary serves as the static database for card details (name, type, benefits)
CARD_DATA = {
    # Debit Cards
    'classic_debit': {'name': 'Classic Debit Card', 'type': 'debit', 'benefits': ['Easy Access to Funds', 'Online & POS Payments', 'Secure Transactions']},
    'platinum_debit': {'name': 'Platinum Debit Card', 'type': 'debit', 'benefits': ['High Transaction Limit', 'Global Acceptance', 'Reward Points']},
    'gold_debit': {'name': 'Gold Debit Card', 'type': 'debit', 'benefits': ['Reward Points', 'Secure Transactions', 'ATM Withdrawal Limit']},
    'contactless_debit': {'name': 'Contactless Debit Card', 'type': 'debit', 'benefits': ['Tap and Pay Convenience', 'Fast Checkout', 'Low Value Payments']},
    'international_debit': {'name': 'International Debit Card', 'type': 'debit', 'benefits': ['Worldwide Acceptance', 'Forex Benefits', 'International POS']},
    'virtual_debit': {'name': 'Virtual Debit Card', 'type': 'debit', 'benefits': ['Online Only', 'Enhanced Security', 'Disposable Card Number']},
    # Credit Cards
    'classic_credit': {'name': 'Classic Credit Card', 'type': 'credit', 'benefits': ['Low Annual Fee', 'Basic Rewards Program', 'Flexible Repayments']},
    'platinum_credit': {'name': 'Platinum Credit Card', 'type': 'credit', 'benefits': ['Higher Credit Limit', 'Airport Lounge Access', 'Travel Insurance']},
    'gold_credit': {'name': 'Gold Credit Card', 'type': 'credit', 'benefits': ['Exclusive Offers', 'Cashback Rewards', 'EMI Options']},
    'elite_credit': {'name': 'Elite Credit Card', 'type': 'credit', 'benefits': ['Premium Services', 'Dedicated Support', 'High Reward Rate']},
    'business_credit': {'name': 'Business Credit Card', 'type': 'credit', 'benefits': ['Expense Tracking Tools', 'High Spends Limit', 'Corporate Discounts']},
    'secured_credit': {'name': 'Secured Credit Card', 'type': 'credit', 'benefits': ['Build Credit Score', 'Requires Security Deposit', 'Guaranteed Approval']},
}


class CardListView(APIView):
    """
    API Endpoint: /api/cards/ (GET)
    Returns a structured list of all available debit and credit cards with details.
    """
    def get(self, request, format=None):
        # Format the CARD_DATA for clear JSON output
        debit_cards = [
            {'slug': k, 'name': v['name'], 'benefits': v['benefits']} 
            for k, v in CARD_DATA.items() if v['type'] == 'debit'
        ]
        credit_cards = [
            {'slug': k, 'name': v['name'], 'benefits': v['benefits']} 
            for k, v in CARD_DATA.items() if v['type'] == 'credit'
        ]
        
        response_data = {
            'debit_cards': debit_cards,
            'credit_cards': credit_cards
        }
        return Response(response_data, status=status.HTTP_200_OK)


class CardApplyView(APIView):
    """
    API Endpoint: /api/apply/ (POST)
    Handles the submission of a card application form.
    Requires the 'card_type' slug and all form fields in the JSON body.
    """
    def post(self, request, format=None):
        # 1. Check if the submitted card_type is valid
        card_type_slug = request.data.get('card_type')
        if not card_type_slug or card_type_slug not in CARD_DATA:
            return Response(
                {"card_type": ["Invalid or unsupported card type slug provided."]},
                status=status.HTTP_400_BAD_REQUEST
            )

        # 2. Use the Serializer to validate all data against the CardApplication model
        serializer = CardApplicationSerializer(data=request.data)
        
        if serializer.is_valid():
            # Save the application to the database
            application = serializer.save() 
            
            return Response(
                {
                    "message": f"Application for {CARD_DATA[card_type_slug]['name']} submitted successfully.",
                    "application_id": application.pk
                },
                status=status.HTTP_201_CREATED
            )
        
        # 3. Return validation errors if data is invalid
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)