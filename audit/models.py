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


def _incidence_resultat(compte_debit, compte_credit, montant):
    """Effet d'une écriture sur le résultat : une charge débitée (6) ou un produit débité (7) le réduit,
    une charge créditée ou un produit crédité l'augmente."""
    effet = Decimal("0")
    if (compte_debit or "")[:1] in ("6", "7"):
        effet -= montant
    if (compte_credit or "")[:1] in ("6", "7"):
        effet += montant
    return effet


CAPITAUX_PROPRES_DIRECTS = ("10", "11", "13")  # capital et réserves, report à nouveau, produits et charges différés hors cycle


class Ajustement(models.Model):
    """Écriture proposée à l'entité à l'issue des travaux (synthèse des ajustements, annexe de la NAA 580)."""

    class Nature(models.TextChoices):
        AJUSTEMENT = "ajustement", _("Ajustement")
        RECLASSEMENT = "reclassement", _("Reclassement")

    class Statut(models.TextChoices):
        PROPOSE = "propose", _("Proposé à l'entité")
        COMPTABILISE = "comptabilise", _("Comptabilisé par l'entité")
        REFUSE = "refuse", _("Refusé par l'entité")

    mission = models.ForeignKey(Mission, on_delete=models.CASCADE, related_name="ajustements")
    libelle = models.CharField(_("libellé"), max_length=255)
    nature = models.CharField(_("nature"), max_length=12, choices=Nature.choices, default=Nature.AJUSTEMENT,
                              help_text=_("Un reclassement n'a pas d'incidence sur le résultat ni sur les capitaux propres."))
    compte_debit = models.CharField(_("compte débité"), max_length=30)
    compte_credit = models.CharField(_("compte crédité"), max_length=30)
    montant = models.DecimalField(_("montant (DA)"), max_digits=18, decimal_places=2)
    section_dossier = models.CharField(_("section du dossier annuel"), max_length=5, blank=True,
                                       choices=[(ref, f"{ref} – {titre}") for ref, titre, _ in DOSSIER_ANNUEL])
    anomalie = models.ForeignKey("controles.Anomalie", on_delete=models.SET_NULL, null=True, blank=True,
                                 related_name="ajustements", verbose_name=_("anomalie d'origine"))
    statut = models.CharField(_("statut"), max_length=12, choices=Statut.choices, default=Statut.PROPOSE)
    commentaire = models.TextField(_("commentaire"), blank=True, help_text=_("Motif du refus, échange avec l'entité…"))
    cree_le = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["pk"]
        verbose_name = _("ajustement proposé")
        verbose_name_plural = _("ajustements proposés")

    def __str__(self):
        return self.libelle

    @property
    def non_corrige(self):
        return self.statut != self.Statut.COMPTABILISE

    @property
    def incidence_resultat(self):
        if self.nature == self.Nature.RECLASSEMENT:
            return Decimal("0")
        return _incidence_resultat(self.compte_debit, self.compte_credit, self.montant)

    @property
    def incidence_capitaux_propres(self):
        if self.nature == self.Nature.RECLASSEMENT:
            return Decimal("0")
        effet = self.incidence_resultat
        if self.compte_debit.startswith(CAPITAUX_PROPRES_DIRECTS):
            effet -= self.montant
        if self.compte_credit.startswith(CAPITAUX_PROPRES_DIRECTS):
            effet += self.montant
        return effet
