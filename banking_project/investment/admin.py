from django.contrib import admin

from .models import GovernmentStock,PrivateStock,GovernmentScheme,FixedDeposit,MutualFundInvestment,GovernmentInvestment

admin.site.register(GovernmentStock)
admin.site.register(PrivateStock)
admin.site.register(GovernmentScheme)
admin.site.register(FixedDeposit)
admin.site.register(MutualFundInvestment)
admin.site.register(GovernmentInvestment)

