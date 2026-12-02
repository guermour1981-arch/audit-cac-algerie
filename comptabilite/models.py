from decimal import Decimal

from django.conf import settings
from django.db import models
from django.utils.translation import gettext_lazy as _

from dossiers.models import Entite, Mission

ZERO = Decimal("0")


class TypeFichier(models.TextChoices):
    BALANCE = "balance", _("Balance générale")
    GRAND_LIVRE = "grand_livre", _("Grand livre")
    LIASSE = "liasse", _("Liasse fiscale")


class Import(models.Model):
    """Un fichier importé pour une mission. Chaque ligne importée garde la trace de son import."""

    class Statut(models.TextChoices):
        EN_ATTENTE = "attente", _("En attente")
        A_CORRESPONDRE = "correspondance", _("Colonnes à faire correspondre")
        REUSSI = "reussi", _("Importé")
        ECHEC = "echec", _("Échec")

    mission = models.ForeignKey(Mission, on_delete=models.CASCADE, related_name="imports")
    type_fichier = models.CharField(_("type de fichier"), max_length=20, choices=TypeFichier.choices)
    fichier = models.FileField(_("fichier"), upload_to="imports/%Y/")
    nom_original = models.CharField(max_length=255, blank=True)
    statut = models.CharField(max_length=20, choices=Statut.choices, default=Statut.EN_ATTENTE)
    message = models.TextField(blank=True)
    nombre_lignes = models.PositiveIntegerField(default=0)
    correspondance = models.JSONField(default=dict, blank=True)
    importe_par = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)
    importe_le = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-importe_le"]
        verbose_name = _("import")

    def __str__(self):
        return f"{self.get_type_fichier_display()} – {self.nom_original}"


class CorrespondanceColonnes(models.Model):
    """Correspondance des colonnes mémorisée par entité et type de fichier."""

    entite = models.ForeignKey(Entite, on_delete=models.CASCADE, related_name="correspondances")
    type_fichier = models.CharField(max_length=20, choices=TypeFichier.choices)
    correspondance = models.JSONField(default=dict)
    ligne_entete = models.PositiveIntegerField(default=0)
    mis_a_jour_le = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["entite", "type_fichier"], name="correspondance_unique")]


class LigneBalance(models.Model):
    mission = models.ForeignKey(Mission, on_delete=models.CASCADE, related_name="balance")
    source = models.ForeignKey(Import, on_delete=models.CASCADE, related_name="lignes_balance")
    ligne_source = models.PositiveIntegerField(_("ligne dans le fichier"))
    compte = models.CharField(_("compte"), max_length=30, db_index=True)
    libelle = models.CharField(_("libellé"), max_length=255, blank=True)
    ouverture_debit = models.DecimalField(max_digits=18, decimal_places=2, default=ZERO)
    ouverture_credit = models.DecimalField(max_digits=18, decimal_places=2, default=ZERO)
    mouvement_debit = models.DecimalField(max_digits=18, decimal_places=2, default=ZERO)
    mouvement_credit = models.DecimalField(max_digits=18, decimal_places=2, default=ZERO)
    cloture_debit = models.DecimalField(max_digits=18, decimal_places=2, default=ZERO)
    cloture_credit = models.DecimalField(max_digits=18, decimal_places=2, default=ZERO)

    class Meta:
        ordering = ["compte"]
        verbose_name = _("ligne de balance")

    @property
    def classe(self):
        return self.compte[:1]

    @property
    def solde_ouverture(self):
        """Solde d'ouverture signé : positif = débiteur."""
        return self.ouverture_debit - self.ouverture_credit

    @property
    def solde_cloture(self):
        """Solde de clôture signé : positif = débiteur."""
        return self.cloture_debit - self.cloture_credit


class Ecriture(models.Model):
    mission = models.ForeignKey(Mission, on_delete=models.CASCADE, related_name="ecritures")
    source = models.ForeignKey(Import, on_delete=models.CASCADE, related_name="ecritures")
    ligne_source = models.PositiveIntegerField()
    date = models.DateField(null=True, blank=True)
    journal = models.CharField(max_length=30, blank=True)
    piece = models.CharField(_("n° de pièce"), max_length=60, blank=True)
    compte = models.CharField(max_length=30, db_index=True)
    libelle = models.CharField(max_length=255, blank=True)
    debit = models.DecimalField(max_digits=18, decimal_places=2, default=ZERO)
    credit = models.DecimalField(max_digits=18, decimal_places=2, default=ZERO)

    class Meta:
        ordering = ["date", "journal", "piece", "ligne_source"]
        verbose_name = _("écriture")


class ValeurLiasse(models.Model):
    """Montant lu dans la liasse fiscale, à confirmer quand la lecture est incertaine."""

    class Methode(models.TextChoices):
        TEXTE = "texte", _("Lecture du PDF")
        OCR = "ocr", _("Reconnaissance de caractères (OCR)")
        MANUEL = "manuel", _("Saisie manuelle")

    mission = models.ForeignKey(Mission, on_delete=models.CASCADE, related_name="liasse")
    source = models.ForeignKey(Import, on_delete=models.CASCADE, null=True, blank=True, related_name="valeurs_liasse")
    poste = models.CharField(_("poste"), max_length=40)
    libelle = models.CharField(_("libellé lu"), max_length=255, blank=True)
    montant = models.DecimalField(_("montant N"), max_digits=18, decimal_places=2, null=True, blank=True)
    montant_n1 = models.DecimalField(_("montant N-1"), max_digits=18, decimal_places=2, null=True, blank=True)
    page = models.PositiveIntegerField(null=True, blank=True)
    methode = models.CharField(max_length=10, choices=Methode.choices, default=Methode.TEXTE)
    confiance = models.FloatField(_("confiance de lecture"), default=1.0)
    confirme = models.BooleanField(_("confirmé par la commissaire aux comptes"), default=False)

    class Meta:
        ordering = ["poste"]
        constraints = [models.UniqueConstraint(fields=["mission", "poste"], name="poste_liasse_unique")]

    @property
    def a_confirmer(self):
        return not self.confirme and (self.methode == self.Methode.OCR or self.confiance < 0.9)
