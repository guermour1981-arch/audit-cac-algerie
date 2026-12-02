from decimal import Decimal

from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.utils.translation import gettext_lazy as _

from dossiers.models import Mission

from . import seuil as calcul

POURCENTAGE = [MinValueValidator(Decimal("0.01")), MaxValueValidator(Decimal("100"))]


class SeuilSignification(models.Model):
    """Seuil de signification retenu pour une mission (NAA 320 ; feuille C11 du dossier type CNC).

    Le montant de la base est figé au moment de l'enregistrement : si la balance est réimportée,
    l'écran signale l'écart au lieu de modifier silencieusement le seuil documenté.
    """

    BASE_CHOICES = [(code, b.libelle) for code, b in calcul.BASES.items()]

    mission = models.OneToOneField(Mission, on_delete=models.CASCADE, related_name="seuil")
    base = models.CharField(_("base de calcul"), max_length=20, choices=BASE_CHOICES)
    montant_base = models.DecimalField(_("montant de la base (DA)"), max_digits=18, decimal_places=2)
    taux = models.DecimalField(_("taux appliqué (%)"), max_digits=5, decimal_places=2, validators=POURCENTAGE)
    taux_planification = models.DecimalField(
        _("seuil de planification (% du seuil)"), max_digits=5, decimal_places=2,
        default=calcul.PLANIFICATION_DEFAUT, validators=POURCENTAGE,
        help_text=_("Seuil utilisé pour les travaux (signification opérationnelle), en général 50 à 75 %."),
    )
    taux_negligeable = models.DecimalField(
        _("anomalies manifestement insignifiantes (% du seuil)"), max_digits=5, decimal_places=2,
        default=calcul.NEGLIGEABLE_DEFAUT, validators=POURCENTAGE,
        help_text=_("En dessous, les anomalies ne sont pas cumulées, en général 1 à 5 %."),
    )
    variation_significative = models.DecimalField(
        _("variation relative à expliquer (%)"), max_digits=5, decimal_places=2, default=Decimal("10"),
        validators=POURCENTAGE,
        help_text=_("Revue analytique : une rubrique est à expliquer si sa variation dépasse ce pourcentage "
                    "et le seuil de planification."),
    )
    justification = models.TextField(
        _("justification du choix"),
        help_text=_("Pourquoi cette base et ce taux : utilisateurs des comptes, risques, stabilité du résultat…"),
    )
    etabli_par = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)
    etabli_le = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = _("seuil de signification")
        verbose_name_plural = _("seuils de signification")

    def __str__(self):
        return f"Seuil {self.mission} : {self.seuil_global} DA"

    @property
    def montants(self):
        return calcul.calculer(self.montant_base, self.taux, self.taux_planification, self.taux_negligeable)

    @property
    def seuil_global(self):
        return self.montants[0]

    @property
    def seuil_planification(self):
        return self.montants[1]

    @property
    def seuil_negligeable(self):
        return self.montants[2]

    @property
    def definition_base(self):
        return calcul.BASES[self.base]

    @property
    def taux_hors_fourchette(self):
        b = self.definition_base
        return not (b.taux_min <= self.taux <= b.taux_max)
