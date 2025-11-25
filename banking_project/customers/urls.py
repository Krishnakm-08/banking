# customer/urls.py (Example)

from django.urls import path
from . import views

urlpatterns = [
    # Use the .as_view() method for the Class-Based View
    path('list/', views.CustomerListAPIView.as_view(), name='customer-list'), 
    path('<str:customer_id>/', views.customer_detail, name='customer-detail'),
]