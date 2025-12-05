from django.urls import path
from .views import (LoanProductCreateAPIView,LoanApplicationCreateAPIView,
    LoanApplicationListAPIView,
    LoanApplicationStatusUpdateAPIView,LoanApplicationAdminListAPIView,CalculateEMIView)

urlpatterns = [
    path('admin/create/', LoanProductCreateAPIView.as_view(), name='loan-create'),
    path("apply/", LoanApplicationCreateAPIView.as_view(), name="loan-apply"),
    path("my-applications/", LoanApplicationListAPIView.as_view(), name="loan-my-apps"),
    path("admin/loan-applications/<int:pk>/status/", LoanApplicationStatusUpdateAPIView.as_view(),name="loan-application-status"),
    path("admin/loan-applications/", LoanApplicationAdminListAPIView.as_view(),
         name="admin-loan-applications"),
    path("calculate-emi/", CalculateEMIView.as_view(), name="calculate-emi"),     


]


