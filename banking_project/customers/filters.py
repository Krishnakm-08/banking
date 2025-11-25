import django_filters
from authentication.models import UserProfile # Import your model

class CustomerFilter(django_filters.FilterSet):
    # Filter by the 'status' field (e.g., /api/customers/?status=active)
    # The ChoiceFilter works well with the STATUS_CHOICES defined in your model
    status = django_filters.ChoiceFilter(
        field_name='status', 
        choices=UserProfile.STATUS_CHOICES
    )
    
    # Search by Customer ID (exact match, or use a lookup_expr for partial match)
    customer_id = django_filters.CharFilter(
        field_name='customer_id', 
        lookup_expr='icontains' # case-insensitive partial match
    )

    # Search by Full Name (case-insensitive partial match)
    full_name = django_filters.CharFilter(
        field_name='full_name', 
        lookup_expr='icontains'
    )
    
    # Search by User Email (which is on the related User model)
    # We use 'user__email' to traverse the OneToOneField relationship
    email = django_filters.CharFilter(
        field_name='user__email', 
        lookup_expr='icontains'
    )

    class Meta:
        model = UserProfile
        fields = ['status', 'customer_id', 'full_name', 'email']