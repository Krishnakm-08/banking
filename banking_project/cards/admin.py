from django.contrib import admin

from . models import CardCategory,CardApplication,Card


admin.site.register(CardApplication)
admin.site.register(CardCategory)
admin.site.register(Card)
