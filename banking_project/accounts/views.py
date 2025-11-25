from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAdminUser
from rest_framework.response import Response
from rest_framework import status
from .models import Branch, Account
from .serializers import BranchSerializer, AccountCreateSerializer
import logging

# Set up logging for error tracking
logger = logging.getLogger(__name__)

# ----- Branch IFSC Lookup -----
@api_view(['GET'])
@permission_classes([IsAdminUser])
def get_ifsc_by_branch(request):
    branch_name = request.query_params.get('branch_name', None)

    if not branch_name:
        return Response(
            {"detail": "The 'branch_name' query parameter is required for lookup."},
            status=status.HTTP_400_BAD_REQUEST
        )

    try:
        branch = Branch.objects.get(name__iexact=branch_name)
        serializer = BranchSerializer(branch)
        return Response(serializer.data, status=status.HTTP_200_OK)

    except Branch.DoesNotExist:
        logger.warning(f"Branch lookup failed for name: {branch_name}")
        return Response(
            {"detail": f"Branch '{branch_name}' not found. Please check the spelling."},
            status=status.HTTP_404_NOT_FOUND
        )
    except Exception as e:
        logger.error(f"Error during IFSC lookup for branch '{branch_name}': {e}", exc_info=True)
        return Response(
            {"detail": "An internal server error occurred during lookup."},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


# ----- Create Account -----
@api_view(['POST'])
@permission_classes([IsAdminUser])
def create_new_account(request):
    serializer = AccountCreateSerializer(data=request.data)

    if serializer.is_valid():
        try:
            user_id = request.data.get("user")  # this should come from your POST data
            account = serializer.save(user_id=user_id)

            # Return full account details
            response_serializer = AccountCreateSerializer(account)
            return Response(response_serializer.data, status=status.HTTP_201_CREATED)
        except Exception as e:
            logger.error(f"Error saving new account: {e}", exc_info=True)
            return Response(
                {"detail": "Error processing account creation.", "error": str(e)}, 
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
    
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


# ----- Update Account -----
@api_view(['PUT', 'PATCH'])
@permission_classes([IsAdminUser])
def update_account(request, pk):
    """
    Update an existing account by its primary key.
    PUT: Full update
    PATCH: Partial update
    """
    try:
        account = Account.objects.get(pk=pk)
    except Account.DoesNotExist:
        return Response({"detail": "Account not found."}, status=status.HTTP_404_NOT_FOUND)

    serializer = AccountCreateSerializer(account, data=request.data, partial=True)
    if serializer.is_valid():
        serializer.save()
        return Response(serializer.data)
    
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)



# ----- Get or Delete Account -----
@api_view(['GET', 'DELETE'])
@permission_classes([IsAdminUser])
def account_detail(request, pk):
    """
    GET: Retrieve account details by primary key.
    DELETE: Delete account by primary key.
    """
    try:
        account = Account.objects.get(pk=pk)
    except Account.DoesNotExist:
        return Response({"detail": "Account not found."}, status=status.HTTP_404_NOT_FOUND)

    if request.method == 'GET':
        serializer = AccountCreateSerializer(account)
        return Response(serializer.data)

    if request.method == 'DELETE':
        try:
            account.delete()
            return Response({"detail": "Account deleted successfully."}, status=status.HTTP_204_NO_CONTENT)
        except Exception as e:
            logger.error(f"Error deleting account: {e}", exc_info=True)
            return Response({"detail": "Error deleting account."}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
        
         # ----- Search Accounts -----
@api_view(['GET'])
@permission_classes([IsAdminUser])
def search_accounts(request):
    """
    Search accounts by account_number or mobile_number.
    Query parameters:
        - account_number
        - mobile_number
    """
    account_number = request.query_params.get('account_number', None)
    mobile_number = request.query_params.get('mobile_number', None)

    if not account_number and not mobile_number:
        return Response(
            {"detail": "Please provide 'account_number' or 'mobile_number' query parameter."},
            status=status.HTTP_400_BAD_REQUEST
        )

    accounts = Account.objects.all()

    if account_number:
        accounts = accounts.filter(account_number__iexact=account_number)
    if mobile_number:
        accounts = accounts.filter(mobile_number__iexact=mobile_number)

    if not accounts.exists():
        return Response({"detail": "No accounts found."}, status=status.HTTP_404_NOT_FOUND)

    serializer = AccountCreateSerializer(accounts, many=True)
    return Response(serializer.data)
    

