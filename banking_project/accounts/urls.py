# accounts/urls.py

from django.urls import path
from . import views

urlpatterns = [
    # Branch IFSC lookup
    path('branch/ifsc/', views.get_all_ifsc_codes, name='get-ifsc-by-branch'),

    # Account operations
    path('admin/create/', views.create_new_account, name='create-account'),
    path('admin/<int:pk>/update/', views.update_account, name='update-account'),
    path('admin/<int:pk>/delete/get/', views.account_detail, name='delete-account'),
    path('admin/search/', views.search_accounts, name='search-accounts'),
    path('admin/all_accounts/', views.list_all_customer_accounts, name='search-accounts'),
    path('deposit/request/', views.DepositRequestAPIView.as_view(), name='deposit-request'), 
    # Step 2: Verify OTP and finalize credit
    path('deposit/verify/', views.DepositVerifyAPIView.as_view(), name='deposit-verify'),

   
    path('account/open/submit/', views.AccountOpenSubmitAPIView.as_view(), name='account_open_submit'),
    path('account/open/verify-otp/', views.AccountOpenVerifyOTPAPIView.as_view(), name='account_open_verify_otp'),
]
