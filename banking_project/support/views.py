# support/views.py

from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework import status,generics,filters

from loan.permissions import IsUserRole,IsAdmin,IsSubAdmin ,IsAdminOrSubAdmin # your custom permission

from .models import SupportTicket, SupportMessage
from .serializers import (
    SupportTicketCreateSerializer,
    SupportTicketListSerializer,
    SupportTicketDetailSerializer,
        AdminSupportTicketListSerializer,
    AdminSupportTicketDetailSerializer,
    AdminTicketStatusUpdateSerializer,
)
from datetime import date # <-- Add this
from django.db.models import Q # <-- Add this
from django.utils.dateparse import parse_date # <-- Add this (assuming this is the intended utility)
AUTO_REPLY = """
Dear Customer,

Thank you for contacting us. We have received your request regarding your issue.
Our team is currently reviewing the details. Most cases are solved within 2–3 working hours.
If more time is needed, we will escalate the matter for further verification.

We will update you as soon as the review is completed.
Thank you for your patience.

Regards,  
Bank Support Team
"""


class CreateSupportTicketView(APIView):
    permission_classes = [IsAuthenticated, IsUserRole]

    def post(self, request):
        serializer = SupportTicketCreateSerializer(data=request.data)
        if serializer.is_valid():
            # Save ticket + user email
            ticket = serializer.save(
                user=request.user,
                user_email=request.user.email  # store user email
            )  # Save user message
            SupportMessage.objects.create(
                ticket=ticket,
                sender_type="user",
                body=ticket.message
            )

            # Save automatic system reply
            SupportMessage.objects.create(
                ticket=ticket,
                sender_type="system",
                body=AUTO_REPLY.strip()
            )

            detail = SupportTicketDetailSerializer(ticket)
            return Response(detail.data, status=status.HTTP_201_CREATED)

        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class UserSupportTicketListView(APIView):
    permission_classes = [IsAuthenticated, IsUserRole]

    def get(self, request):
        tickets = SupportTicket.objects.filter(user=request.user).order_by("-created_at")
        serializer = SupportTicketListSerializer(tickets, many=True)
        return Response(serializer.data)


class UserSupportTicketDetailView(APIView):
    permission_classes = [IsAuthenticated, IsUserRole]

    def get(self, request, ticket_id):
        try:
            ticket = SupportTicket.objects.get(id=ticket_id, user=request.user)
        except SupportTicket.DoesNotExist:
            return Response({"error": "Ticket not found"}, status=404)

        serializer = SupportTicketDetailSerializer(ticket)
        return Response(serializer.data)



# --------------------------ADMIN SIDE REQUEST-------------------------------------------------------------

class AdminSupportTicketListView(generics.ListAPIView):
    """
    Admin: list tickets with filters:
      - ?status=pending OR solved
      - ?mm=12&dd=05&yy=2024  (single date filter)
      - ?date=2024-12-05        (alternative single date)
      - ?search=alice OR ?search=234   (search by user name or ticket id)
      - pagination supported via DRF defaults
    """
    permission_classes = [IsAuthenticated, IsAdminOrSubAdmin]
    serializer_class = AdminSupportTicketListSerializer
    queryset = SupportTicket.objects.all().order_by("-created_at")

    def get_queryset(self):
        qs = super().get_queryset()

        request = self.request
        params = request.query_params

        # Status filter
        status_param = params.get("status")
        if status_param:
            qs = qs.filter(status__iexact=status_param)

        # Date filter: try mm/dd/yy style
        mm = params.get("mm")
        dd = params.get("dd")
        yy = params.get("yy")

        if mm and dd and yy:
            # try to build YYYY-MM-DD
            try:
                # handle yy possibly 2-digit
                yy_int = int(yy)
                if len(yy) == 2:
                    # assume 20xx for two-digit years (adjust if needed)
                    yy_int = 2000 + yy_int
                mm_int = int(mm)
                dd_int = int(dd)
                filter_date = date(yy_int, mm_int, dd_int)
                qs = qs.filter(created_at__date=filter_date)
            except Exception:
                pass

        # Accept an alternative `date` param in ISO format YYYY-MM-DD
        date_param = params.get("date")
        if date_param:
            try:
                parsed = parse_date(date_param)
                if parsed:
                    qs = qs.filter(created_at__date=parsed)
            except Exception:
                pass

        # Search by user name (first_name/last_name) OR ticket id OR user_email
        search = params.get("search")
        if search:
            search = search.strip()
            q = Q(id__iexact=search) | Q(user_email__icontains=search)
            # search in linked user first_name / last_name / email
            q |= Q(user__first_name__icontains=search)
            q |= Q(user__last_name__icontains=search)
            q |= Q(user__email__icontains=search)
            qs = qs.filter(q)

        return qs


class AdminSupportTicketDetailView(generics.RetrieveAPIView):
    """
    Retrieve full ticket details (including messages).
    """
    permission_classes = [IsAuthenticated, IsAdminOrSubAdmin]
    serializer_class = AdminSupportTicketDetailSerializer
    lookup_field = "id"
    queryset = SupportTicket.objects.all()


class AdminUpdateTicketStatusView(APIView):
    """
    PATCH /admin/support/tickets/<id>/update-status/
    Body: { "status": "solved" } or { "status": "pending" }

    This changes status but DOES NOT send any email automatically.
    """
    permission_classes = [IsAuthenticated, IsAdminOrSubAdmin]

    def patch(self, request, ticket_id):
        try:
            ticket = SupportTicket.objects.get(id=ticket_id)
        except SupportTicket.DoesNotExist:
            return Response({"detail": "Ticket not found."}, status=status.HTTP_404_NOT_FOUND)

        serializer = AdminTicketStatusUpdateSerializer(ticket, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()
            return Response({"detail": "Status updated.", "ticket_id": ticket.id, "status": ticket.status})
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)