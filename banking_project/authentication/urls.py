from django.urls import path
from . import views

urlpatterns = [
    # Auth
    path('signup/', views.signup),
    path('verify-otp/', views.verify_otp),
    path('resend-otp/', views.resend_otp),

    path('login/', views.login),
    path('logout/', views.logout),

    # Password
    path('forgot-password/', views.forgot_password),
    path('reset-password/', views.reset_password),
    path('reset-password-otp/', views.verify_reset_otp),
    
    path('change-password/', views.change_password),

    # Profile
    path('me/', views.me),
    path('profile/', views.profile),   # GET and PUT

    path("manage-subadmin/<int:user_id>/", views.manage_subadmin),
    path("all-subadmins/", views.all_subadmins),


]
