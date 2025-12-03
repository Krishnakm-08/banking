from django.contrib import admin

from .models import GovernmentStock,PrivateStock,GovernmentScheme,FixedDeposit,MutualFundInvestment

admin.site.register(GovernmentStock)
admin.site.register(PrivateStock)
admin.site.register(GovernmentScheme)
admin.site.register(FixedDeposit)
admin.site.register(MutualFundInvestment)

