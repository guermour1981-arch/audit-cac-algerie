from django.conf import settings
from django.db import models
from django.urls import reverse
from django.utils.translation import gettext_lazy as _

from . import referentiel


class Cabinet(models.Model):
    """Identité du commissaire aux comptes, reprise sur chaque rapport (décret exécutif 11-202)."""

    nom = models.CharField(_("nom du commissaire aux comptes"), max_length=200)
    numero_agrement = models.CharField(_("numéro d'agrément"), max_length=50, blank=True)
    numero_inscription = models.CharField(_("numéro d'inscription au tableau de la Chambre"), max_length=50, blank=True)
    adresse = models.TextField(_("adresse"), blank=True)
    telephone = models.CharField(_("téléphone"), max_length=50, blank=True)
    email = models.EmailField(_("e-mail"), blank=True)
    cachet = models.ImageField(_("image du cachet"), upload_to="cabinet/", blank=True)
    signature = models.ImageField(_("image de la signature"), upload_to="cabinet/", blank=True)

    class Meta:
        verbose_name = _("cabinet")
        verbose_name_plural = _("cabinet")

    def __str__(self):
        return self.nom


class Entite(models.Model):
    """Entité contrôlée (client)."""

    class Forme(models.TextChoices):
        SPA = "SPA", _("Société par actions (SPA)")
        SARL = "SARL", _("Société à responsabilité limitée (SARL)")
        EURL = "EURL", _("Entreprise unipersonnelle à responsabilité limitée (EURL)")
        SNC = "SNC", _("Société en nom collectif (SNC)")
        EPE = "EPE", _("Entreprise publique économique (EPE)")
        EPIC = "EPIC", _("Établissement public à caractère industriel et commercial (EPIC)")
        ASSOCIATION = "ASSO", _("Association")
        AUTRE = "AUTRE", _("Autre")

    raison_sociale = models.CharField(_("raison sociale"), max_length=255)
    raison_sociale_ar = models.CharField(_("raison sociale en arabe"), max_length=255, blank=True)
    forme_juridique = models.CharField(_("forme juridique"), max_length=10, choices=Forme.choices, default=Forme.SPA)
    nif = models.CharField(_("NIF"), max_length=30, blank=True)
    nis = models.CharField(_("NIS"), max_length=30, blank=True)
    registre_commerce = models.CharField(_("n° de registre de commerce"), max_length=50, blank=True)
    adresse = models.TextField(_("adresse du siège"), blank=True)
    capital_social = models.DecimalField(_("capital social (DA)"), max_digits=18, decimal_places=2, null=True, blank=True)
    cotee = models.BooleanField(_("entité cotée"), default=False, help_text=_("Détermine l'application de la NAA 701."))
    activite = models.CharField(_("activité principale"), max_length=255, blank=True)
    date_creation = models.DateField(_("date de création"), null=True, blank=True)
    cree_le = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = _("entité contrôlée")
        verbose_name_plural = _("entités contrôlées")
        ordering = ["raison_sociale"]

    def __str__(self):
        return self.raison_sociale

    def get_absolute_url(self):
        return reverse("dossiers:entite", args=[self.pk])


class Mission(models.Model):
    """Mission de commissariat aux comptes pour un exercice donné."""

    class Statut(models.TextChoices):
        ACCEPTATION = "acceptation", _("Acceptation du mandat")
        CONNAISSANCE = "connaissance", _("Prise de connaissance")
        CONTROLE_INTERNE = "controle_interne", _("Évaluation du contrôle interne")
        PLANIFICATION = "planification", _("Planification")
        CONTROLE_COMPTES = "controle_comptes", _("Contrôle des comptes")
        FINALISATION = "finalisation", _("Finalisation")
        RAPPORTS = "rapports", _("Rapports")
        CLOTUREE = "cloturee", _("Clôturée")

    entite = models.ForeignKey(Entite, on_delete=models.PROTECT, related_name="missions", verbose_name=_("entité"))
    exercice_debut = models.DateField(_("début de l'exercice"))
    exercice_fin = models.DateField(_("clôture de l'exercice"))
    mandat_debut = models.PositiveIntegerField(_("premier exercice du mandat"), null=True, blank=True)
    mandat_fin = models.PositiveIntegerField(_("dernier exercice du mandat"), null=True, blank=True)
    date_designation = models.DateField(_("date de désignation"), null=True, blank=True)
    date_arrete_comptes = models.DateField(_("date d'arrêté des comptes"), null=True, blank=True)
    date_reception_comptes = models.DateField(_("date de réception des comptes arrêtés"), null=True, blank=True)
    date_assemblee = models.DateField(_("date prévue de l'assemblée générale"), null=True, blank=True)
    statut = models.CharField(_("étape"), max_length=20, choices=Statut.choices, default=Statut.ACCEPTATION)
    mission_precedente = models.ForeignKey(
        "self", on_delete=models.SET_NULL, null=True, blank=True, related_name="+", verbose_name=_("mission N-1")
    )
    cree_le = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = _("mission")
        verbose_name_plural = _("missions")
        ordering = ["entite__raison_sociale", "-exercice_fin"]
        constraints = [models.UniqueConstraint(fields=["entite", "exercice_fin"], name="mission_unique_par_exercice")]

    def __str__(self):
        return f"{self.entite} – exercice clos le {self.exercice_fin:%d/%m/%Y}"

    def get_absolute_url(self):
        return reverse("dossiers:mission", args=[self.pk])

    @property
    def annee(self):
        return self.exercice_fin.year

    def save(self, *args, **kwargs):
        if self.mission_precedente_id is None and self.entite_id:
            self.mission_precedente = (
                Mission.objects.filter(entite_id=self.entite_id, exercice_fin__lt=self.exercice_fin)
                .exclude(pk=self.pk)
                .order_by("-exercice_fin")
                .first()
            )
        super().save(*args, **kwargs)


class PieceDossier(models.Model):
    """Pièce classée selon la référence du dossier type du CNC."""

    DOSSIER_CHOICES = [(code, titre) for code, (titre, _) in referentiel.DOSSIERS.items()]

    entite = models.ForeignKey(Entite, on_delete=models.CASCADE, related_name="pieces", verbose_name=_("entité"))
    mission = models.ForeignKey(
        Mission, on_delete=models.CASCADE, null=True, blank=True, related_name="pieces",
        help_text=_("Vide pour les pièces du dossier permanent."),
    )
    dossier = models.CharField(_("dossier"), max_length=5, choices=DOSSIER_CHOICES)
    reference = models.CharField(_("référence"), max_length=20)
    titre = models.CharField(_("titre"), max_length=255)
    fichier = models.FileField(_("fichier"), upload_to="pieces/%Y/", blank=True)
    commentaire = models.TextField(_("commentaire"), blank=True)
    date_mise_a_jour = models.DateField(_("date de mise à jour"), null=True, blank=True)
    ajoute_par = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)
    ajoute_le = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = _("pièce du dossier")
        verbose_name_plural = _("pièces du dossier")
        ordering = ["dossier", "reference", "-ajoute_le"]

    def __str__(self):
        return f"{self.reference} – {self.titre}"
