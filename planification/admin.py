from django.contrib import admin

from .models import SeuilSignification


@admin.register(SeuilSignification)
class SeuilSignificationAdmin(admin.ModelAdmin):
    list_display = ("mission", "base", "montant_base", "taux", "etabli_le")
