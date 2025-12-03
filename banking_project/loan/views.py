from django.shortcuts import render

# Create your views here.
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from .serializers import LoanProductSerializer,LoanApplicationSerializer,LoanApplicationAdminListSerializer
from .models import LoanProduct,LoanApplication
from authentication.permissions import IsAdmin,IsUserRole 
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
    permission_classes = [IsAuthenticated, IsUserRole]
    serializer_class = LoanApplicationSerializer

    def perform_create(self, serializer):
        # set user from request
        serializer.save(user=self.request.user)


# User list their applications
class LoanApplicationListAPIView(generics.ListAPIView):
    permission_classes = [IsAuthenticated, IsUserRole]
    serializer_class = LoanApplicationSerializer

    def get_queryset(self):
        return LoanApplication.objects.filter(user=self.request.user).order_by("-created_at")


# Admin approve/reject view (admin-only)
class LoanApplicationStatusUpdateAPIView(APIView):
    permission_classes = [IsAuthenticated, IsAdmin]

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
    permission_classes = [IsAuthenticated, IsAdmin]
    serializer_class = LoanApplicationAdminListSerializer

    def get_queryset(self):
        status_filter = self.request.query_params.get("status")
        qs = LoanApplication.objects.all().order_by("-created_at")

        if status_filter in ["pending", "approved", "rejected"]:
            qs = qs.filter(status=status_filter)

        return qs


 
