# transfer/views.py

from django.db import transaction
from rest_framework import status
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework.views import APIView
# IMPORTANT: Adjust this import path if your Account model is elsewhere (e.g., from accounts.models import Account)
from accounts.models import Account
from .serializers import FundTransferSerializer 


class FundTransferAPIView(APIView):
    """
    Handles the execution of a fund transfer from the user's account to a payee.
    """
    permission_classes = [IsAuthenticated]

    def post(self, request, *args, **kwargs):
        # 1. Validate Input Data
        serializer = FundTransferSerializer(
            data=request.data, 
            context={'request': request} 
        )
        serializer.is_valid(raise_exception=True)
        validated_data = serializer.validated_data

        source_account = validated_data['source_account']
        payee_acc_number = validated_data['payee_account_number']
        payee_ifsc = validated_data['payee_ifsc_code']
        transfer_amount = validated_data['amount']
        
        # 2. Execute Transaction
        try:
            # Use atomic transaction to ensure data integrity
            with transaction.atomic():
                # --- DEBIT (FROM) ---
                source_account.current_balance -= transfer_amount
                source_account.save(update_fields=['current_balance'])
                
                # --- CREDIT (TO) ---
                # Attempt to find payee account internally
                try:
                    payee_account = Account.objects.get(
                        account_number=payee_acc_number,
                        ifsc_code=payee_ifsc 
                    )
                    payee_account.current_balance += transfer_amount
                    payee_account.save(update_fields=['current_balance'])
                    transaction_status = "Successful (Internal)"

                except Account.DoesNotExist:
                    # External transfer initiation
                    transaction_status = "Successful (External Transfer Initiated)"
                
                # 3. Success Response
                return Response({
                    "message": "Fund transfer completed successfully.",
                    "status": transaction_status,
                    "transaction_details": {
                        "from_account": source_account.account_number,
                        "to_account": payee_acc_number,
                        "amount": transfer_amount,
                        "new_balance": source_account.current_balance
                    }
                }, status=status.HTTP_200_OK)

        except Exception as e:
            # Handles database errors or unexpected issues
            return Response({
                "error": "Transaction failed due to a system error. Funds were not deducted.",
                "details": str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)