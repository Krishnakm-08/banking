# card_app/urls.py
from django.urls import path
from .views import CardListView, CardApplyView

urlpatterns = [
    # GET: Lists all cards and their associated details (used for the front-end selection screen)
    path('cards/', CardListView.as_view(), name='api-card-list'), 
    
    # POST: Accepts the application form data for any card
    path('apply/', CardApplyView.as_view(), name='api-card-apply'),
]