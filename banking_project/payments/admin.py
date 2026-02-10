from django.contrib import admin
from .models import Biller,PaymentTransaction,RechargePlan,RechargeTransaction,SavedCreditCard,CreditCardTransaction
# Register your models here.


admin.site.register(Biller)
admin.site.register(PaymentTransaction)
admin.site.register(RechargeTransaction)
admin.site.register(RechargePlan)
admin.site.register(SavedCreditCard)
admin.site.register(CreditCardTransaction)