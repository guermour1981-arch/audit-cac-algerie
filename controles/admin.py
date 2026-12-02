from django.contrib import admin

from .models import Anomalie


@admin.register(Anomalie)
class AnomalieAdmin(admin.ModelAdmin):
    list_display = ("mission", "titre", "gravite", "statut", "toujours_presente")
    list_filter = ("gravite", "statut", "famille")
