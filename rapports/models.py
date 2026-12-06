from django.db import models
from django.utils.translation import gettext_lazy as _

from dossiers.models import Mission


class Rapport(models.Model):
    """Paramètres et textes d'un rapport. Les textes non retouchés sont rédigés à la volée (redaction.py)."""

    class Type(models.TextChoices):
        GENERAL = "general", _("Rapport général")
        SPECIAL = "special", _("Rapport spécial sur les conventions réglementées")
        MISSION = "mission", _("Lettre de mission")
        AFFIRMATION = "affirmation", _("Lettre d'affirmation de la direction")
        GOUVERNANCE = "gouvernance", _("Lettre à la gouvernance")

    class Opinion(models.TextChoices):
        SANS_RESERVE = "sans_reserve", _("Opinion sans réserve")
        AVEC_RESERVE = "avec_reserve", _("Opinion avec réserve")
        DEFAVORABLE = "defavorable", _("Opinion défavorable")
        IMPOSSIBILITE = "impossibilite", _("Impossibilité d'exprimer une opinion")

    class Nature(models.TextChoices):
        ANOMALIES = "anomalies", _("Anomalies significatives dans les états financiers")
        LIMITATION = "limitation", _("Impossibilité de collecter des éléments probants suffisants")

    mission = models.ForeignKey(Mission, on_delete=models.CASCADE, related_name="rapports")
    type = models.CharField(_("type"), max_length=15, choices=Type.choices)
    opinion = models.CharField(_("opinion"), max_length=15, choices=Opinion.choices, default=Opinion.SANS_RESERVE)
    nature_modification = models.CharField(_("nature du problème"), max_length=12, choices=Nature.choices, blank=True)
    incidence_diffuse = models.BooleanField(_("incidence diffuse"), default=False,
                                            help_text=_("NAA 705 : l'incidence touche-t-elle de nombreux postes ou l'ensemble des états financiers ?"))
    fondement_modification = models.TextField(
        _("description du problème"), blank=True,
        help_text=_("Repris dans « Fondement de l'opinion » : nature du problème, montants, postes concernés, incidence chiffrée si possible."),
    )
    inclure_questions_cles = models.BooleanField(
        _("inclure les questions clés de l'audit"), default=False,
        help_text=_("Obligatoire pour une entité cotée (NAA 701), facultatif sinon."),
    )
    destinataire = models.CharField(_("destinataire"), max_length=255, blank=True)
    lieu = models.CharField(_("lieu de signature"), max_length=100, blank=True)
    date_rapport = models.DateField(_("date du rapport"), null=True, blank=True,
                                    help_text=_("Date de fin effective des travaux (arrêté, point 1.2.2)."))
    honoraires = models.DecimalField(_("honoraires annuels hors taxes (DA)"), max_digits=18, decimal_places=2, null=True, blank=True)
    signataires_entite = models.TextField(
        _("signataires pour l'entité"), blank=True,
        help_text=_("Une ligne par signataire, nom et qualité (ex. : M. X, président-directeur général)."),
    )
    textes = models.JSONField(default=dict, blank=True, help_text=_("Textes retouchés, par section."))
    modifie_le = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = _("rapport")
        constraints = [models.UniqueConstraint(fields=["mission", "type"], name="rapport_unique_par_type")]

    def __str__(self):
        return f"{self.get_type_display()} – {self.mission}"

    @property
    def opinion_modifiee(self):
        return self.opinion != self.Opinion.SANS_RESERVE

    @property
    def est_lettre(self):
        return self.type in (self.Type.MISSION, self.Type.AFFIRMATION, self.Type.GOUVERNANCE)


class QuestionCle(models.Model):
    """Question clé de l'audit (NAA 701)."""

    rapport = models.ForeignKey(Rapport, on_delete=models.CASCADE, related_name="questions_cles")
    titre = models.CharField(_("intitulé"), max_length=255)
    raison = models.TextField(_("pourquoi c'est une question clé"))
    reponse = models.TextField(_("réponse apportée dans l'audit"))
    renvoi_note = models.CharField(_("note de l'annexe"), max_length=50, blank=True)
    justifie_reserve = models.BooleanField(
        _("cette question justifie une réserve"), default=False,
        help_text=_("NAA 701 § 12 et 15 : une telle question doit figurer dans le fondement de l'opinion, pas ici."),
    )

    class Meta:
        ordering = ["pk"]


class ParagrapheComplementaire(models.Model):
    """Paragraphe d'observations ou « autre point » (NAA 706)."""

    class Type(models.TextChoices):
        OBSERVATION = "observation", _("Paragraphe d'observations")
        AUTRE_POINT = "autre_point", _("Autre point")

    rapport = models.ForeignKey(Rapport, on_delete=models.CASCADE, related_name="paragraphes")
    type = models.CharField(_("type"), max_length=12, choices=Type.choices)
    titre = models.CharField(_("intitulé"), max_length=255, blank=True,
                             help_text=_("Ex. : incertitude significative liée à la continuité d'exploitation."))
    texte = models.TextField(_("texte"), help_text=_("Commencer par « Nous attirons votre attention sur… » pour une observation."))
    renvoi_note = models.CharField(_("note de l'annexe"), max_length=50, blank=True)

    class Meta:
        ordering = ["type", "pk"]


class ConventionReglementee(models.Model):
    """Convention entre l'entité et un dirigeant, administrateur ou associé (rapport spécial)."""

    mission = models.ForeignKey(Mission, on_delete=models.CASCADE, related_name="conventions")
    personne_interessee = models.CharField(_("personne intéressée"), max_length=255)
    qualite = models.CharField(_("qualité"), max_length=255, help_text=_("Ex. : administrateur, directeur général, associé détenant plus de 10 %."))
    objet = models.TextField(_("nature et objet"))
    modalites = models.TextField(_("modalités essentielles"), blank=True, help_text=_("Prix, durée, taux, garanties…"))
    montant = models.DecimalField(_("montant de l'exercice (DA)"), max_digits=18, decimal_places=2, null=True, blank=True)
    conclue_exercice = models.BooleanField(_("conclue au cours de l'exercice"), default=True,
                                           help_text=_("Décocher pour une convention antérieure dont l'exécution s'est poursuivie."))
    autorisee = models.BooleanField(_("autorisée préalablement"), default=True)
    date_autorisation = models.DateField(_("date de l'autorisation"), null=True, blank=True)

    class Meta:
        ordering = ["-conclue_exercice", "pk"]
        verbose_name = _("convention réglementée")
        verbose_name_plural = _("conventions réglementées")

    def __str__(self):
        return f"{self.personne_interessee} – {self.objet[:60]}"
