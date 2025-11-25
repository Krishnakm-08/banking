from django.contrib import admin
from .models import Branch, Account

# 1. Register the Branch model (Admin must populate this table first)
@admin.register(Branch)
class BranchAdmin(admin.ModelAdmin):
    list_display = ('name', 'ifsc_code', 'address')
    search_fields = ('name', 'ifsc_code')
    list_filter = ('name',)
    fields = ('name', 'ifsc_code', 'address')


# 2. Register the Account model with customization
@admin.register(Account)
class AccountAdmin(admin.ModelAdmin):
    # What to show in the list view
    list_display = ('account_number', 'user', 'branch', 'ifsc_code', 'account_type', 'status', 'current_balance')
    
    # Fields to search
    search_fields = ('account_number', 'user__email', 'user__first_name', 'branch__name', 'ifsc_code')
    
    # Group fields into logical fieldsets matching your UI screenshots
    fieldsets = (
        ('Customer and Account Details', {
            # Admin only enters the 'branch' (and other required fields)
            'fields': ('user', 'account_number', 'opening_date', 'account_type', 'status', 'branch'),
        }),
        ('Auto-Generated Details', {
            'fields': ('ifsc_code',), # Display the IFSC field here, but it's read-only
        }),
        ('Financial Details', {
            'fields': ('opening_balance', 'current_balance', 'interest_rate'),
        }),
        ('Nominee Details', {
            'fields': ('nominee_name', 'nominee_relationship', 'nominee_dob', 'nominee_contact'),
            'classes': ('collapse',), 
        }),
    )

    # Make the IFSC code read-only since it's populated from the branch model's save method
    readonly_fields = ('ifsc_code',)