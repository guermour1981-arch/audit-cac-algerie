from django import forms

from .models import Cabinet, Entite, Mission, PieceDossier
from .referentiel import toutes_les_references

DATE = forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d")


class CabinetForm(forms.ModelForm):
    class Meta:
        model = Cabinet
        fields = ["nom", "numero_agrement", "numero_inscription", "adresse", "telephone", "email", "cachet", "signature"]


class EntiteForm(forms.ModelForm):
    class Meta:
        model = Entite
        fields = [
            "raison_sociale", "raison_sociale_ar", "forme_juridique", "activite", "nif", "nis",
            "registre_commerce", "adresse", "capital_social", "cotee", "date_creation",
        ]
        widgets = {"date_creation": DATE}


class MissionForm(forms.ModelForm):
    class Meta:
        model = Mission
        fields = [
            "exercice_debut", "exercice_fin", "mandat_debut", "mandat_fin", "date_designation",
            "date_arrete_comptes", "date_reception_comptes", "date_assemblee", "statut",
        ]
        widgets = {f: DATE for f in [
            "exercice_debut", "exercice_fin", "date_designation", "date_arrete_comptes",
            "date_reception_comptes", "date_assemblee",
        ]}

    def clean(self):
        donnees = super().clean()
        debut, fin = donnees.get("exercice_debut"), donnees.get("exercice_fin")
        if debut and fin and debut >= fin:
            self.add_error("exercice_fin", "La clôture doit être postérieure au début de l'exercice.")
        return donnees


class PieceForm(forms.ModelForm):
    reference = forms.ChoiceField(label="Référence CNC")

    class Meta:
        model = PieceDossier
        fields = ["reference", "titre", "fichier", "date_mise_a_jour", "commentaire"]
        widgets = {"date_mise_a_jour": DATE}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["reference"].choices = [
            (f"{code}|{ref}", f"{ref} – {designation}") for code, ref, designation, _ in toutes_les_references()
        ]
        self.fields["titre"].required = False
