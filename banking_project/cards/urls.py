# card_app/urls.py
from django.urls import path
from .views import (
    CardCategoryListView,
    CardCategoryDetailView,
    CardApplicationCreateView,
    CardApplicationListView,
    ReplaceCardDetailView, 
    BlockCardRequestView,
    ReplaceCardListView,
    CardApplicationDetailView
)

urlpatterns = [
    # Card Categories
    path('card-categories/', CardCategoryListView.as_view(), name='card-category-list'),  # GET all / POST create
    path('card-categories/<int:id>/', CardCategoryDetailView.as_view(), name='card-category-detail'),  # GET / PATCH / DELETE single

    # Card Applications
    path('apply-card/', CardApplicationCreateView.as_view(), name='card-application-create'),  # POST apply
    path('applications/', CardApplicationListView.as_view(), name='card-application-list'),  # GET all applications
    path("admin/card-update/<application_id>/", CardApplicationDetailView.as_view(), name='card-application-update'),

    path('replace-list/', ReplaceCardListView.as_view(), name='replace-card-list'), 
    
    # 2. User/Admin Detail View of a Single Card (GET, before block/replace submission)
    path('replace/<int:card_id>/', ReplaceCardDetailView.as_view(), name='replace-card-detail'), 
    
    # 3. User submits Block Request (POST)
    path('block/', BlockCardRequestView.as_view(), name='block-card-request'),
]
