from django import forms

from .models import ConventionReglementee, ParagrapheComplementaire, QuestionCle, Rapport

DATE = forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d")


class ParametresGeneralForm(forms.ModelForm):
    class Meta:
        model = Rapport
        fields = ["opinion", "nature_modification", "incidence_diffuse", "fondement_modification",
                  "inclure_questions_cles", "destinataire", "lieu", "date_rapport"]
        widgets = {"date_rapport": DATE, "fondement_modification": forms.Textarea(attrs={"rows": 4, "style": "width:100%"}),
                   "destinataire": forms.TextInput(attrs={"style": "width:100%"})}

    def clean(self):
        d = super().clean()
        if d.get("opinion") and d["opinion"] != Rapport.Opinion.SANS_RESERVE and not d.get("nature_modification"):
            self.add_error("nature_modification", "Précisez la nature du problème pour une opinion modifiée.")
        return d


class ParametresSpecialForm(forms.ModelForm):
    class Meta:
        model = Rapport
        fields = ["destinataire", "lieu", "date_rapport"]
        widgets = {"date_rapport": DATE, "destinataire": forms.TextInput(attrs={"style": "width:100%"})}


class ParametresLettreForm(forms.ModelForm):
    """Lettre de mission, lettre d'affirmation et lettre à la gouvernance."""

    class Meta:
        model = Rapport
        fields = ["destinataire", "lieu", "date_rapport", "honoraires", "signataires_entite"]
        widgets = {"date_rapport": DATE, "destinataire": forms.TextInput(attrs={"style": "width:100%"}),
                   "signataires_entite": forms.Textarea(attrs={"rows": 2, "style": "width:100%"})}
        labels = {"date_rapport": "Date de la lettre"}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        type_ = self.instance.type
        if type_ != Rapport.Type.MISSION:
            del self.fields["honoraires"]
        if type_ == Rapport.Type.GOUVERNANCE:
            del self.fields["signataires_entite"]
        elif type_ == Rapport.Type.AFFIRMATION:
            self.fields["date_rapport"].help_text = "NAA 580 : au plus près de la date du rapport général, jamais après."
            self.fields["signataires_entite"].help_text = (
                "Une ligne par signataire : en principe le premier dirigeant et le responsable financier.")


class QuestionCleForm(forms.ModelForm):
    class Meta:
        model = QuestionCle
        fields = ["titre", "raison", "reponse", "renvoi_note", "justifie_reserve"]
        widgets = {"raison": forms.Textarea(attrs={"rows": 3}), "reponse": forms.Textarea(attrs={"rows": 3})}

    def clean_justifie_reserve(self):
        if self.cleaned_data["justifie_reserve"]:
            raise forms.ValidationError(
                "Une question qui justifie une réserve ne peut pas être une question clé : décrivez-la dans "
                "« Fondement de l'opinion » (NAA 701 § 12 et 15)."
            )
        return False


class ParagrapheForm(forms.ModelForm):
    class Meta:
        model = ParagrapheComplementaire
        fields = ["type", "titre", "texte", "renvoi_note"]
        widgets = {"texte": forms.Textarea(attrs={"rows": 3})}


class ConventionForm(forms.ModelForm):
    class Meta:
        model = ConventionReglementee
        fields = ["personne_interessee", "qualite", "objet", "modalites", "montant", "conclue_exercice", "autorisee", "date_autorisation"]
        widgets = {"objet": forms.Textarea(attrs={"rows": 2}), "modalites": forms.Textarea(attrs={"rows": 2}), "date_autorisation": DATE}
