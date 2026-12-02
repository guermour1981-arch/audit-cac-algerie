from django.contrib import admin

from .models import Ajustement, FeuilleTravail, Seuil


@admin.register(Seuil)
class SeuilAdmin(admin.ModelAdmin):
    list_display = ("mission", "base", "seuil_signification", "seuil_execution", "seuil_insignifiant")


@admin.register(FeuilleTravail)
class FeuilleTravailAdmin(admin.ModelAdmin):
    list_display = ("mission", "section", "statut", "modifie_le")
    list_filter = ("statut", "section")


@admin.register(Ajustement)
class AjustementAdmin(admin.ModelAdmin):
    list_display = ("mission", "libelle", "compte_debit", "compte_credit", "montant", "statut")
    list_filter = ("statut", "nature")
