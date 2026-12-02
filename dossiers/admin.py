from django.contrib import admin

from .models import Cabinet, Entite, Mission, PieceDossier

admin.site.site_header = "Audit légal – administration"


@admin.register(Entite)
class EntiteAdmin(admin.ModelAdmin):
    list_display = ("raison_sociale", "forme_juridique", "nif", "cotee")
    search_fields = ("raison_sociale", "nif", "registre_commerce")


@admin.register(Mission)
class MissionAdmin(admin.ModelAdmin):
    list_display = ("entite", "exercice_fin", "statut")
    list_filter = ("statut",)


admin.site.register(Cabinet)
admin.site.register(PieceDossier)
