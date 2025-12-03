from django.urls import path
from .views import( BillPaymentListCreateView, BillerListView , DropdownChoicesView,   RechargePlanListView,    RechargeInitiateView,
                   UpiInitiateView,SavedCreditCardListCreateView,SavedCreditCardListCreateView,CreditCardBillInitiateView,
                   CreateStripePaymentIntentView,UpdateStripePaymentStatusView)
urlpatterns = [
    # Endpoint to get the list of billers for the dropdown
    
    path('billers/', BillerListView.as_view(), name='biller-list'),
    
    # API endpoint for Pay Bills / Recharge transactions
    
    path('bills/', BillPaymentListCreateView.as_view(), name='bill-payment-list-create'),
    path('recharge/choices/', DropdownChoicesView.as_view(), name='recharge-dropdown-choices'),
    
    # 2. API to get and filter Recharge Plans based on selection/search
    # Filters: ?type=MOBILE&operator=JIO&circle=MH&category=UNLIMITED&search=1000
    path('recharge/plans/', RechargePlanListView.as_view(), name='recharge-plan-list'),
    
    # 3. API endpoint to initiate the final transaction
    path('recharge/initiate/', RechargeInitiateView.as_view(), name='recharge-initiate'),

    path('upi/initiate/', UpiInitiateView.as_view(), name='upi-initiate'),

     # --- NEW: Credit Card Bill Payment Endpoints ---
    
    # List all saved cards for the user (GET) and Add a new card (POST)
    path('cards/', SavedCreditCardListCreateView.as_view(), name='saved-card-list-create'),
    
    # Initiate the credit card bill payment
    path('ccbill/initiate/', CreditCardBillInitiateView.as_view(), name='ccbill-initiate'),

    path("stripe/create-intent/", CreateStripePaymentIntentView.as_view(), name="create-stripe-intent"),
    path("stripe/update-status/", UpdateStripePaymentStatusView.as_view(), name="update-stripe-status"),

    
]