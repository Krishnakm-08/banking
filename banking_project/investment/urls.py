from django.urls import path
from .views import (
    PrivateStockCreateView,
    PrivateStockListView,
    GovernmentStockCreateView,
    GovernmentStockListView,MutualFundDetailView,
    MutualFundCreateView, SendDematOTPView,
    VerifyDematOTPView,
    DematPersonalDetailsView,
    DematReviewView,CreateDematAccountView,FDCreateView,FDConfirmView,FDPaymentSummaryView,
        GovernmentSchemeListView, GovernmentSchemeDetailView,
GovernmentInvestmentProfileCreateView, GovernmentInvestmentDetailView,
    GovernmentContributionCreateView,GovernmentPaymentSummaryView,VerifyGovUPIView,AllInvestmentsView,EditInvestmentView,AdminInvestmentListView,
    FDSendOTPView,FDVerifyOTPView,WalletToAccountWithdrawView
)

from .views import SendOTPView1,VerifyOTPView1

urlpatterns = [
    path("private-stocks/create/", PrivateStockCreateView.as_view()),
    path("private-stocks/list/", PrivateStockListView.as_view()),

    path("government-stock/create/",GovernmentStockCreateView.as_view()),
    path("government-stock/list/",GovernmentStockListView.as_view()),

    path("mutual/create/", MutualFundCreateView.as_view(), name="mutual-create"),
    path("mutual/<int:investment_id>/", MutualFundDetailView.as_view(), name="mutual-detail"),
    # path("mutual/send-otp/", SendOTPView.as_view(), name="mutual-send-otp"),
    # path("mutual/verify-otp/", VerifyOTPView.as_view(), name="mutual-verify-otp"),


    path("demat/send-otp/", SendDematOTPView.as_view(), name="demat-send-otp"),
    path("demat/verify-otp/", VerifyDematOTPView.as_view(), name="demat-verify-otp"),
    path("demat/details/<int:id>/", DematPersonalDetailsView.as_view(), name="demat-details"),
    path("demat/review/<int:id>/", DematReviewView.as_view(), name="demat-review"),
    path("demat/create/<int:demat_id>/", CreateDematAccountView.as_view(), name="demat-create"),

    path("fd/create/", FDCreateView.as_view(), name="fd-create"),
    path("fd/<int:id>/confirm/", FDConfirmView.as_view(), name="fd-confirm"),
    path("fd/send-otp/", FDSendOTPView.as_view(), name="fd-send-otp"),
    path("fd/verify-otp/", FDVerifyOTPView.as_view(), name="fd-verify-otp"),
    path("fd/<int:id>/summary/", FDPaymentSummaryView.as_view(), name="fd-summary"),


    path("schemes/", GovernmentSchemeListView.as_view(), name="gov-scheme-list"),
    path("schemes/<int:id>/", GovernmentSchemeDetailView.as_view(), name="gov-scheme-detail"),

    path("investments/create/", GovernmentInvestmentProfileCreateView.as_view(), name="gov-invest-create"),
    path("investments/<int:id>/", GovernmentInvestmentDetailView.as_view(), name="gov-invest-detail"),

    # path("investments/send-otp/", SendGovOTPView.as_view(), name="gov-send-otp"),
    # path("investments/verify-otp/", VerifyGovOTPView.as_view(), name="gov-verify-otp"),

    # urls.py (append)
    path("investments/add-contribution/", GovernmentContributionCreateView.as_view(), name="gov-add-contribution"),
    path("investments/verify-upi/", VerifyGovUPIView.as_view(), name="gov-verify-upi"),
    path("investments/<int:id>/payment-summary/", GovernmentPaymentSummaryView.as_view(), name="gov-payment-summary"),


    path("investment/investments/edit/<str:investment_type>/<int:investment_id>/",EditInvestmentView.as_view(), name='edit-investment'),
    path("investments/", AllInvestmentsView.as_view()),


    path("otp/send/", SendOTPView1.as_view(), name="otp-send"),
    path("otp/verify/", VerifyOTPView1.as_view(), name="otp-verify"),


    path("admin/investments/", AdminInvestmentListView.as_view(), name="admin-investments"),

    path("wallet/withdraw/", WalletToAccountWithdrawView.as_view()),



]

