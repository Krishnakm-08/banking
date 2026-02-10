# transfer/urls.py

from django.urls import path
from .views import FundTransferAPIView,TransactionListView,DashboardSummaryView

urlpatterns = [
    # Endpoint to initiate the fund transfer
    path('initiate/', FundTransferAPIView.as_view(), name='initiate-transfer'), 
    
    # path('admin//transaction/summary/',TransactionSummaryView.as_view(), name='admin-transactions-summary'),
    path('admin/transactions/', TransactionListView.as_view(), name='admin-transactions-list'),
    path("admin/dashboard-summary/",DashboardSummaryView.as_view())
]