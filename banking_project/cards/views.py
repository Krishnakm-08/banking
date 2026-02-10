# card_app/views.py

from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status, permissions
from .models import CardCategory, CardApplication,Card
from .serializers import (CardCategorySerializer, CardApplicationSerializer,BlockCardRequestSerializer,
    ReplaceCardListSerializer,CardDetailSerializer)
from django.db.models import Q # Import Q for complex lookups

# ⭐️ Import Account model for validation in the Create View ⭐️
# Assuming 'accounts.models' is where your Account model is located
from accounts.models import Account 
from loan.permissions import IsSubAdmin,IsAdmin,IsUserRole,IsAdminOrSubAdmin
from rest_framework.permissions import IsAuthenticated
# --------------------------------------------------------
# CARD CATEGORY LIST / CREATE
# --------------------------------------------------------
class CardCategoryListView(APIView):
    """
    GET  → Anyone logged in can view active categories
    POST → Admin or superuser can add categories
    """
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        categories = CardCategory.objects.filter(is_active=True)
        serializer = CardCategorySerializer(categories, many=True)
        return Response(serializer.data, status=200)

    def post(self, request):
        if not (request.user.is_staff or request.user.is_superuser):
            return Response({"error": "Only admin or superuser can add categories."}, status=403)

        card_slug = request.data.get("card_slug")
        if not card_slug:
            return Response({"message": "card_slug is required"}, status=status.HTTP_400_BAD_REQUEST)

        data = request.data.copy()
        cleaned_slug = card_slug.strip()
        data['card_slug'] = cleaned_slug

        serializer = CardCategorySerializer(data=data)
        if serializer.is_valid():
            serializer.save()
            return Response({"message": "Card category created successfully"}, status=201)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


# --------------------------------------------------------
# CARD CATEGORY DETAIL (GET / PATCH / DELETE)
# --------------------------------------------------------
class CardCategoryDetailView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get_object(self, id):
        try:
            return CardCategory.objects.get(id=id)
        except CardCategory.DoesNotExist:
            return None

    def get(self, request, id):
        category = self.get_object(id)
        if not category:
            return Response({"error": "Category not found"}, status=404)
        serializer = CardCategorySerializer(category)
        return Response(serializer.data, status=200)

    def patch(self, request, id):
        if not (request.user.is_staff or request.user.is_superuser):
            return Response({"error": "Only admin or superuser can update categories."}, status=403)

        category = self.get_object(id)
        if not category:
            return Response({"error": "Category not found"}, status=status.HTTP_404_NOT_FOUND)

        serializer = CardCategorySerializer(category, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()
            return Response({"message": "Category updated successfully"}, status=200)
        return Response(serializer.errors, status=400)

    def delete(self, request, id):
        if not (request.user.is_staff or request.user.is_superuser):
            return Response({"error": "Only admin or superuser can delete categories."}, status=403)

        category = self.get_object(id)
        if not category:
            return Response({"error": "Category not found"}, status=404)
        category.delete()
        return Response({"message": "Category deleted successfully"}, status=200)


# --------------------------------------------------------
# USER APPLIES FOR A CARD
# --------------------------------------------------------
class CardApplicationCreateView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):

        # ❌ Admin cannot apply
        if request.user.is_staff or request.user.is_superuser:
            return Response({"error": "Admin cannot apply for cards."}, status=403)

        # FIX: User may have multiple accounts → pick primary/main one
        user_account = Account.objects.filter(user=request.user).order_by('id').first()

        if not user_account:
            return Response(
                {"error": "You do not have an active bank account. Cannot apply for card."},
                status=400
            )

        # Auto attach linked_account
        data = request.data.copy()
        data["linked_account"] = user_account.id
        data["account_number"] = user_account.account_number

        serializer = CardApplicationSerializer(data=data, context={'request': request})

        if serializer.is_valid():
            serializer.save(linked_account=user_account)
            return Response({"message": "Card application submitted successfully."}, status=201)

        return Response(serializer.errors, status=400)

# --------------------------------------------------------
# ADMIN OR SUPERUSER VIEWS ALL CARD APPLICATIONS (List View)
# --------------------------------------------------------
class CardApplicationListView(APIView):
    """
    GET /api/applications/ → Displays the simplified dashboard list.
    """
    permission_classes = [IsAuthenticated,IsAdmin]

    def get(self, request):
        # 1. Permission Check
        if not (request.user.is_staff or request.user.is_superuser):
            return Response({"error": "Only admin or superuser can view all applications."}, status=status.HTTP_403_FORBIDDEN)

        # ⭐️ Optimized Query ⭐️
        applications = CardApplication.objects.select_related('card_category', 'linked_account').all()
        
        # 2. Filtering (e.g., by Card Category ID)
        category_id = request.query_params.get('category')
        if category_id:
            applications = applications.filter(card_category__id=category_id)

        # 3. Searching (Search across multiple fields)
        search_query = request.query_params.get('search')
        if search_query:
            applications = applications.filter(
                Q(account_holder_name__icontains=search_query) |
                Q(account_number__icontains=search_query) |
                Q(ifsc_code__icontains=search_query)
            )

        # 4. Ordering/Sorting
        applications = applications.order_by('-applied_on') 

        # 5. Serialization (Uses the CardApplicationSerializer optimized for dashboard)
        serializer = CardApplicationSerializer(applications, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)
    
    
class CardApplicationDetailView(APIView):
    permission_classes = [IsAuthenticated, IsAdmin]

    def get(self, request, application_id):
        """Admin can view a single card application"""
        try:
            application = CardApplication.objects.get(id=application_id)
        except CardApplication.DoesNotExist:
            return Response({"error": "Application not found."}, status=404)

        serializer = CardApplicationSerializer(application)
        return Response(serializer.data, status=200)

    def patch(self, request, application_id):
        """Admin can approve or reject the application"""
        try:
            application = CardApplication.objects.get(id=application_id)
        except CardApplication.DoesNotExist:
            return Response({"error": "Application not found."}, status=404)

        status_value = request.data.get("status")

        if status_value not in ["approved", "rejected"]:
            return Response({
                "error": "Invalid status. Allowed: approved, rejected"
            }, status=400)

        application.status = status_value
        application.save()

        return Response({
            "message": f"Application {status_value} successfully.",
            "application_id": application.id,
            "new_status": application.status
        }, status=200)


    
class ReplaceCardListView(APIView):
    """
    GET: Displays the simplified dashboard list for replacement actions.
    ACCESS: Admin/Superuser only.
    """
    permission_classes = [IsAdminOrSubAdmin,IsAuthenticated]

    def get(self, request):
        # ⭐️ ADMIN/SUPERUSER CHECK ⭐️
        if not (request.user.is_staff or request.user.is_superuser):
            return Response({"error": "Only admin or superuser can view replacement requests."}, status=status.HTTP_403_FORBIDDEN)

        # Fetch issued cards that are not permanently blocked/terminated
        cards = Card.objects.select_related('card_category', 'linked_account').exclude(status='Terminated')
        
        # Add filtering/sorting here if needed...
        
        serializer = ReplaceCardListSerializer(cards, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)


# --------------------------------------------------------
# ⭐️ REVISED VIEW: GET CARD DETAILS FOR REPLACEMENT/BLOCK (DETAIL) ⭐️
# Endpoint: /api/cards/replace/<int:card_id>/
# ACCESS: Admin/Superuser only (to fetch details of ANY card).
# --------------------------------------------------------
class ReplaceCardDetailView(APIView):
    """
    GET: Fetches details of a single card for display before admin block/replacement action.
    """
    permission_classes = [IsAuthenticated,IsAdminOrSubAdmin]

    def get(self, request, card_id):
        # ⭐️ ADMIN/SUPERUSER CHECK ⭐️
        if not (request.user.is_staff or request.user.is_superuser):
            return Response({"error": "Only admin or superuser can access this card detail view."}, status=status.HTTP_403_FORBIDDEN)
            
        try:
            card = Card.objects.select_related('card_category', 'linked_account').get(id=card_id)
            
            # 🛑 REMOVED: The previous user-ownership check has been removed.
            
            serializer = CardDetailSerializer(card)
            return Response(serializer.data, status=status.HTTP_200_OK)

        except Card.DoesNotExist:
            return Response({"error": "Card not found."}, status=status.HTTP_404_NOT_FOUND)


# --------------------------------------------------------
# ⭐️ REVISED VIEW: POST SUBMIT CARD BLOCK REQUEST ⭐️
# Endpoint: /api/cards/block/
# ACCESS: Admin/Superuser only (to block ANY card).
# --------------------------------------------------------
class BlockCardRequestView(APIView):
    """
    POST: Submits a request to block a card (temporary or permanent) with a reason.
    """
    permission_classes = [IsAuthenticated,IsAdminOrSubAdmin]

    def post(self, request):
        # ⭐️ ADMIN/SUPERUSER CHECK ⭐️
        if not (request.user.is_staff or request.user.is_superuser):
            return Response({"error": "Only admin or superuser can block a card via this endpoint."}, status=status.HTTP_403_FORBIDDEN)
            
        serializer = BlockCardRequestSerializer(data=request.data)

        if serializer.is_valid():
            data = serializer.validated_data
            card_id = data['card_id']
            block_type = data['block_type']
            reason = data['reason']
            
            try:
                card = Card.objects.get(id=card_id)
                
                # 🛑 REMOVED: The previous user-ownership check has been removed.
                
                # Update card status
                card.status = f'Blocked ({block_type})'
                # card.save() 
                
                # TODO: Implement logging/background task for the block request
                
                return Response(
                    {"message": f"Admin request processed. Card ID {card_id} status updated to: {card.status}"}, 
                    status=status.HTTP_200_OK
                )
            
            except Card.DoesNotExist:
                return Response({"error": "Invalid Card ID."}, status=status.HTTP_400_BAD_REQUEST)
        
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)