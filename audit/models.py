from decimal import Decimal

from django.conf import settings
from django.db import models
from django.utils.translation import gettext_lazy as _

from dossiers.models import Mission
from dossiers.referentiel import DOSSIER_ANNUEL

from . import calculs


class Seuil(models.Model):
    """Seuil de signification de la mission (NAA 320), documenté pour le dossier C11."""

    BASE_CHOICES = [(code, v[0]) for code, v in calculs.BASES.items()]

    mission = models.OneToOneField(Mission, on_delete=models.CASCADE, related_name="seuil")
    base = models.CharField(_("base retenue"), max_length=30, choices=BASE_CHOICES)
    montant_base = models.DecimalField(_("montant de la base (DA)"), max_digits=18, decimal_places=2)
    base_calculee = models.DecimalField(
        _("montant calculé depuis la balance"), max_digits=18, decimal_places=2, null=True, blank=True,
        help_text=_("Conservé pour tracer une éventuelle correction manuelle de la base."),
    )
    taux = models.DecimalField(_("taux appliqué (%)"), max_digits=5, decimal_places=2)
    taux_execution = models.DecimalField(_("seuil d'exécution (% du seuil)"), max_digits=5, decimal_places=2, default=Decimal("75"))
    taux_insignifiant = models.DecimalField(
        _("anomalies manifestement insignifiantes (% du seuil)"), max_digits=5, decimal_places=2, default=Decimal("5")
    )
    seuil_variation_pct = models.DecimalField(
        _("variation à expliquer en revue analytique (%)"), max_digits=5, decimal_places=2, default=Decimal("20")
    )
    seuil_signification = models.DecimalField(_("seuil de signification (DA)"), max_digits=18, decimal_places=2, editable=False)
    seuil_execution = models.DecimalField(_("seuil d'exécution (DA)"), max_digits=18, decimal_places=2, editable=False)
    seuil_insignifiant = models.DecimalField(_("seuil des anomalies insignifiantes (DA)"), max_digits=18, decimal_places=2, editable=False)
    justification = models.TextField(_("justification du choix"))
    fixe_par = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)
    modifie_le = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = _("seuil de signification")
        verbose_name_plural = _("seuils de signification")

    def __str__(self):
        return f"Seuil {self.mission} : {self.seuil_signification} DA"

    def save(self, *args, **kwargs):
        s = calculs.calculer_seuils(self.montant_base, self.taux, self.taux_execution, self.taux_insignifiant)
        self.seuil_signification, self.seuil_execution, self.seuil_insignifiant = s.signification, s.execution, s.insignifiant
        super().save(*args, **kwargs)

    @property
    def base_modifiee(self):
        return self.base_calculee is not None and abs(self.montant_base - self.base_calculee) > Decimal("1")


class FeuilleTravail(models.Model):
    """Feuille de travail d'une section du dossier annuel de révision (ARA à ARQ)."""

    SECTION_CHOICES = [(ref, f"{ref} – {titre}") for ref, titre, _ in DOSSIER_ANNUEL]

    class Statut(models.TextChoices):
        A_FAIRE = "a_faire", _("À faire")
        EN_COURS = "en_cours", _("En cours")
        TERMINEE = "terminee", _("Terminée")

    mission = models.ForeignKey(Mission, on_delete=models.CASCADE, related_name="feuilles")
    section = models.CharField(_("section"), max_length=5, choices=SECTION_CHOICES)
    statut = models.CharField(_("statut"), max_length=10, choices=Statut.choices, default=Statut.A_FAIRE)
    travaux = models.TextField(_("travaux réalisés"), blank=True)
    conclusion = models.TextField(_("conclusion"), blank=True)
    modifie_par = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)
    modifie_le = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = _("feuille de travail")
        verbose_name_plural = _("feuilles de travail")
        ordering = ["section"]
        constraints = [models.UniqueConstraint(fields=["mission", "section"], name="feuille_unique_par_section")]

    def __str__(self):
        return self.get_section_display()
