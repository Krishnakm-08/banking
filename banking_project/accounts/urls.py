# accounts/urls.py

from django.urls import path
from . import views

urlpatterns = [
    # Branch IFSC lookup
    path('branch/ifsc/', views.get_ifsc_by_branch, name='get-ifsc-by-branch'),

    # Account operations
    path('create/', views.create_new_account, name='create-account'),
    path('<int:pk>/update/', views.update_account, name='update-account'),
    path('<int:pk>/delete/get/', views.account_detail, name='delete-account'),
    path('search/', views.search_accounts, name='search-accounts'),  
]
