from django.contrib import admin

from .models import Import, ValeurLiasse


@admin.register(Import)
class ImportAdmin(admin.ModelAdmin):
    list_display = ("mission", "type_fichier", "nom_original", "statut", "nombre_lignes", "importe_le")


admin.site.register(ValeurLiasse)
