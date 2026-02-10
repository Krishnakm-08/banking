from django.contrib import admin
from .models import Branch, Account,AccountOpeningApplication

admin.site.register(Branch)
admin.site.register(Account)
admin.site.register(AccountOpeningApplication)