# transfer/urls.py

from django.urls import path
from .views import FundTransferAPIView

urlpatterns = [
    # Endpoint to initiate the fund transfer
    path('initiate/', FundTransferAPIView.as_view(), name='initiate-transfer'), 
]