import django_filters
from django.db.models import Q
from django.db.models.functions import Cast
from django.db.models import CharField

from .models import Transaction
class TransactionFilter(django_filters.FilterSet):
    # Date range filter
    start_date = django_filters.IsoDateTimeFilter(field_name="timestamp", lookup_expr='gte')
    end_date = django_filters.IsoDateTimeFilter(field_name="timestamp", lookup_expr='lte')

    # Exact filters
    status = django_filters.ChoiceFilter(field_name='status', choices=Transaction._meta.get_field('status').choices)
    transaction_type = django_filters.ChoiceFilter(field_name='transaction_type', choices=Transaction._meta.get_field('transaction_type').choices)

    # Transaction ID or partial match
    reference_id = django_filters.CharFilter(field_name='reference_id', lookup_expr='icontains')

    # Account number: match either source_account.account_number or payee_account_number
    account_number = django_filters.CharFilter(method='filter_by_account')

    # amount search (partial or exact) - search string will be matched against string form of amount
    amount = django_filters.CharFilter(method='filter_by_amount')

    class Meta:
        model = Transaction
        fields = [
            'start_date', 'end_date', 'status', 'transaction_type', 'reference_id', 'account_number', 'amount'
        ]

    def filter_by_account(self, queryset, name, value):
        value = value.strip()
        return queryset.filter(
            Q(source_account__account_number__icontains=value) |
            Q(payee_account_number__icontains=value)
        )

    def filter_by_amount(self, queryset, name, value):
        value = value.strip()
        if not value:
            return queryset
        # Cast numeric field to text and do icontains so partial match like "25" can find "25000.00"
        return queryset.annotate(amount_text=Cast('amount', CharField())).filter(amount_text__icontains=value)