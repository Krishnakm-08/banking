from django.shortcuts import get_object_or_404, render

# Create your views here.
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from .serializers import LoanProductSerializer,LoanApplicationSerializer,LoanApplicationAdminListSerializer,EMICalculationSerializer,CalculateEMISerializer
from .models import LoanProduct,LoanApplication,EMICalculation
from .permissions import IsAdmin,IsUserRole,IsSubAdmin ,IsAdminOrSubAdmin
from rest_framework import status, generics
from rest_framework.permissions import IsAuthenticated

class LoanProductCreateAPIView(APIView):
    permission_classes = [IsAdmin]   # 🔒 Only admin role can access

    def post(self, request):
        serializer = LoanProductSerializer(data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Response({"message": "Loan Product Added Successfully"}, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    

class LoanApplicationCreateAPIView(generics.CreateAPIView):
    permission_classes = [ IsUserRole,IsAuthenticated]
    serializer_class = LoanApplicationSerializer

    def perform_create(self, serializer):
        # set user from request
        serializer.save(user=self.request.user)


from accounts.models import Account

class LoanApplicationListAPIView(APIView):
    permission_classes = [IsAuthenticated, IsAdminOrSubAdmin]

    def get(self, request, pk=None):
        """
        GET:
        - If pk is None → return list of all loan applications + account summary
        - If pk is provided → return single loan application details
        """
        if pk:
            application = get_object_or_404(LoanApplication, pk=pk)
            serializer = LoanApplicationSerializer(application)
            return Response(serializer.data, status=status.HTTP_200_OK)
        else:
            # List all applications + counts
            applications = LoanApplication.objects.select_related('user', 'loan_product').all().order_by('-created_at')
            serializer = LoanApplicationAdminListSerializer(applications, many=True)

            total_accounts = Account.objects.count()
            total_savings_accounts = Account.objects.filter(account_type="savings").count()
            total_loan_accounts = LoanApplication.objects.filter(status="approved").count()

            return Response({
                "total_accounts": total_accounts,
                "total_savings_accounts": total_savings_accounts,
                "total_loan_accounts": total_loan_accounts,
                "applications": serializer.data
            }, status=status.HTTP_200_OK)

    def patch(self, request, pk):
        """Edit a loan application"""
        application = get_object_or_404(LoanApplication, pk=pk)
        serializer = LoanApplicationSerializer(application, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()
            return Response({"message": "Application updated successfully", "data": serializer.data})
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    def delete(self, request, pk):
        """Delete a loan application"""
        application = get_object_or_404(LoanApplication, pk=pk)
        application.delete()
        return Response({"message": "Application deleted successfully."}, status=status.HTTP_200_OK)


# Admin approve/reject view (admin-only)
class LoanApplicationStatusUpdateAPIView(APIView):
    permission_classes = [IsAuthenticated, IsAdminOrSubAdmin]

    def post(self, request, pk):
        try:
            app = LoanApplication.objects.get(pk=pk)
        except LoanApplication.DoesNotExist:
            return Response({"error": "Application not found."}, status=status.HTTP_404_NOT_FOUND)

        action = request.data.get("action")
        notes = request.data.get("admin_notes", "")

        if action not in ("approve", "reject"):
            return Response({"error": "Action must be 'approve' or 'reject'."}, status=status.HTTP_400_BAD_REQUEST)

        app.admin_notes = notes
        app.status = "approved" if action == "approve" else "rejected"
        app.save()

        return Response({"message": f"Application {app.status}."})   

class LoanApplicationAdminListAPIView(generics.ListAPIView):
    permission_classes = [IsAuthenticated, IsAdminOrSubAdmin]
    serializer_class = LoanApplicationAdminListSerializer

    def get_queryset(self):
        status_filter = self.request.query_params.get("status")
        qs = LoanApplication.objects.all().order_by("-created_at")

        if status_filter in ["pending", "approved", "rejected"]:
            qs = qs.filter(status=status_filter)

        return qs
    

    
class CalculateEMIView(APIView):
    permission_classes = [IsAuthenticated, IsUserRole]

    def post(self, request):
        serializer = CalculateEMISerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        result = serializer.compute_emi(
            loan_amount=data["loan_amount"],
            annual_rate_percent=data["interest_rate"],
            tenure_years=data["tenure_years"],
        )

        if data.get("save"):
            emi_obj = EMICalculation.objects.create(
                user=request.user,
                loan_type=data["loan_type"],
                loan_amount=data["loan_amount"],
                interest_rate=data["interest_rate"],
                tenure_years=data["tenure_years"],
                monthly_emi=result["monthly_emi"],
                total_interest=result["total_interest"],
                total_payable=result["total_payable"],
                principal_amount=result["principal_amount"],
            )
            return Response(
                {"saved": True, "calculation": EMICalculationSerializer(emi_obj).data},
                status=status.HTTP_201_CREATED,
            )

        return Response({"saved": False, "calculation": result}, status=status.HTTP_200_OK)
