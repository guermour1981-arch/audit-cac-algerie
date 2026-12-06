from django.contrib import admin

from .models import ConventionReglementee, ParagrapheComplementaire, QuestionCle, Rapport


class QuestionInline(admin.StackedInline):
    model = QuestionCle
    extra = 0


class ParagrapheInline(admin.StackedInline):
    model = ParagrapheComplementaire
    extra = 0


@admin.register(Rapport)
class RapportAdmin(admin.ModelAdmin):
    list_display = ("mission", "type", "opinion", "date_rapport")
    inlines = [QuestionInline, ParagrapheInline]


@admin.register(ConventionReglementee)
class ConventionAdmin(admin.ModelAdmin):
    list_display = ("mission", "personne_interessee", "qualite", "montant", "autorisee")
