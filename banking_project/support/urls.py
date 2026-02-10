
from django.urls import path
from .views import (
    CreateSupportTicketView,
    UserSupportTicketListView,
    UserSupportTicketDetailView,
    AdminSupportTicketDetailView,
    AdminSupportTicketListView,
    AdminUpdateTicketStatusView
)

urlpatterns = [
    path("tickets/create/", CreateSupportTicketView.as_view()),
    path("tickets/", UserSupportTicketListView.as_view()),
    path("tickets/<int:ticket_id>/", UserSupportTicketDetailView.as_view()),
     path("admin/tickets/", AdminSupportTicketListView.as_view(), name="admin-support-ticket-list"),

    # get detail for a ticket
    path("admin/tickets/<int:id>/", AdminSupportTicketDetailView.as_view(), name="admin-support-ticket-detail"),

    # update status
    path("admin/tickets/<int:ticket_id>/update-status/", AdminUpdateTicketStatusView.as_view(), name="admin-support-ticket-update-status"),
]
