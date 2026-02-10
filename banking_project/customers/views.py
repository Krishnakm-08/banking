# customer/views.py

from rest_framework import generics, status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import filters # Import DRF's built-in search/ordering filters

from authentication.models import UserProfile
from .serializers import CustomerSerializer
# from .permissions import IsAdminUserCustom
from .filters import CustomerFilter # Import your new filter class
from loan.permissions import IsAdminOrSubAdmin,IsAdmin,IsUserRole,IsSubAdmin
from rest_framework.permissions import IsAuthenticated

# ============================================
# LIST CUSTOMERS (Using Class-Based View for filtering/searching)
# ============================================
class CustomerListAPIView(generics.ListAPIView):
    # Only retrieve users with the 'user' role
    queryset = UserProfile.objects.filter(role="user").select_related('user')
    serializer_class = CustomerSerializer
    permission_classes = [IsAuthenticated,IsAdminOrSubAdmin]
    
    # 1. Add the DjangoFilterBackend for custom filters (like status)
    filter_backends = [DjangoFilterBackend, filters.SearchFilter]
    
    # 2. Specify the custom filter class to use
    filterset_class = CustomerFilter 
    
    # 3. Specify the fields that can be searched using the 'search' query parameter
    # e.g., /api/customers/?search=John
    search_fields = ['customer_id', 'full_name', 'user__email'] 
    
    # Optional: Allow ordering of results (e.g., /api/customers/?ordering=-customer_id)
    ordering_fields = ['customer_id', 'full_name', 'status']

# Replace the original function-based view with the CBV:
# @api_view(["GET"]) 
# @permission_classes([IsAdminUserCustom])
# def customer_list(request): 
#     ... (now replaced by the class above)

# GET, UPDATE, DELETE SINGLE CUSTOMER (Keep as is, or convert to a CBV too)
@api_view(["GET", "PUT", "PATCH", "DELETE"])
@permission_classes([IsAuthenticated,IsAdminOrSubAdmin])
def customer_detail(request, customer_id):
    # ... (rest of your customer_detail code is fine)
    try:
        user = UserProfile.objects.get(customer_id=customer_id, role="user")
    except UserProfile.DoesNotExist:
        return Response({"error": "Customer not found"}, status=status.HTTP_404_NOT_FOUND)

    # GET ONE CUSTOMER
    if request.method == "GET":
        serializer = CustomerSerializer(user)
        return Response(serializer.data)

    # UPDATE CUSTOMER
    if request.method in ["PUT", "PATCH"]:
        serializer = CustomerSerializer(user, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    # DELETE CUSTOMER
    if request.method == "DELETE":
        user.delete()
        return Response({"message": "Customer deleted successfully"}, status=status.HTTP_204_NO_CONTENT)