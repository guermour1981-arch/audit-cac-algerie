from django.conf import settings
from django.db import models
from django.utils.translation import gettext_lazy as _

from dossiers.models import Mission


class Anomalie(models.Model):
    """Écart relevé par un contrôle. Reste ouvert tant qu'il n'est pas justifié ou ajusté."""

    class Famille(models.TextChoices):
        INTEGRITE = "integrite", _("Intégrité des données")
        CONCORDANCE = "concordance", _("Concordance avec la liasse")
        COHERENCE = "coherence", _("Cohérence SCF")
        GRAND_LIVRE = "grand_livre", _("Analyse du grand livre")
        LEGAL = "legal", _("Conformité légale")
        ANALYTIQUE = "analytique", _("Revue analytique")

    class Gravite(models.TextChoices):
        BLOQUANTE = "bloquante", _("Bloquante")
        IMPORTANTE = "importante", _("Importante")
        INFO = "info", _("À examiner")

    class Statut(models.TextChoices):
        OUVERTE = "ouverte", _("Ouverte")
        JUSTIFIEE = "justifiee", _("Justifiée")
        AJUSTEE = "ajustee", _("Ajustement proposé")
        SANS_SUITE = "sans_suite", _("Sans suite")

    mission = models.ForeignKey(Mission, on_delete=models.CASCADE, related_name="anomalies")
    controle = models.CharField(_("contrôle"), max_length=40)
    cle = models.CharField(max_length=200, help_text=_("Identifie l'anomalie d'un contrôle à l'autre."))
    famille = models.CharField(max_length=20, choices=Famille.choices)
    gravite = models.CharField(max_length=20, choices=Gravite.choices)
    titre = models.CharField(max_length=255)
    detail = models.TextField(blank=True)
    compte = models.CharField(max_length=30, blank=True)
    montant = models.DecimalField(max_digits=18, decimal_places=2, null=True, blank=True)
    reference = models.CharField(_("référence normative"), max_length=255, blank=True)
    section_dossier = models.CharField(_("section du dossier annuel"), max_length=5, blank=True)
    statut = models.CharField(max_length=20, choices=Statut.choices, default=Statut.OUVERTE)
    justification = models.TextField(blank=True)
    traite_par = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)
    traite_le = models.DateTimeField(null=True, blank=True)
    toujours_presente = models.BooleanField(default=True, help_text=_("Faux si le dernier passage des contrôles ne l'a plus relevée."))
    detectee_le = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-toujours_presente", "gravite", "famille", "compte"]
        constraints = [models.UniqueConstraint(fields=["mission", "cle"], name="anomalie_unique")]
        verbose_name = _("anomalie")

    def __str__(self):
        return self.titre

    @property
    def ouverte(self):
        return self.statut == self.Statut.OUVERTE and self.toujours_presente


class ExecutionControles(models.Model):
    mission = models.ForeignKey(Mission, on_delete=models.CASCADE, related_name="executions")
    lancee_le = models.DateTimeField(auto_now_add=True)
    resultats = models.JSONField(default=list, help_text=_("Liste des contrôles passés avec leur résultat."))

    class Meta:
        ordering = ["-lancee_le"]
