from django import forms

from .lecture import CHAMPS_BALANCE, CHAMPS_GRAND_LIVRE
from .models import TypeFichier, ValeurLiasse

EXTENSIONS = {
    TypeFichier.BALANCE: {".xlsx", ".xlsm", ".xls", ".csv", ".txt"},
    TypeFichier.GRAND_LIVRE: {".xlsx", ".xlsm", ".xls", ".csv", ".txt"},
    TypeFichier.LIASSE: {".pdf"},
}

LIBELLES_CHAMPS = {
    "compte": "N° de compte", "libelle": "Libellé",
    "ouverture_debit": "Solde d'ouverture – débit", "ouverture_credit": "Solde d'ouverture – crédit",
    "mouvement_debit": "Mouvements – débit", "mouvement_credit": "Mouvements – crédit",
    "cloture_debit": "Solde de clôture – débit", "cloture_credit": "Solde de clôture – crédit",
    "ouverture_solde": "Solde d'ouverture (signé)", "cloture_solde": "Solde de clôture (signé)",
    "date": "Date", "journal": "Journal", "piece": "N° de pièce", "debit": "Débit", "credit": "Crédit",
    "solde": "Solde",
}


class ImportForm(forms.Form):
    type_fichier = forms.ChoiceField(label="Type de fichier", choices=TypeFichier.choices)
    fichier = forms.FileField(label="Fichier")

    def clean(self):
        donnees = super().clean()
        fichier, type_fichier = donnees.get("fichier"), donnees.get("type_fichier")
        if fichier and type_fichier:
            nom = fichier.name.lower()
            if not any(nom.endswith(ext) for ext in EXTENSIONS[type_fichier]):
                attendu = ", ".join(sorted(EXTENSIONS[type_fichier]))
                self.add_error("fichier", f"Format attendu pour ce type de fichier : {attendu}.")
        return donnees


class CorrespondanceForm(forms.Form):
    """Choix manuel des colonnes quand la détection automatique échoue."""

    ligne_entete = forms.IntegerField(label="Ligne d'en-tête (1 = première ligne)", min_value=1)

    def __init__(self, *args, type_fichier, entetes, correspondance, ligne_entete, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["ligne_entete"].initial = ligne_entete + 1
        choix = [("", "— non utilisé —")] + [(str(i), f"Col. {i + 1} : {e or '(vide)'}") for i, e in enumerate(entetes)]
        champs = CHAMPS_BALANCE if type_fichier == TypeFichier.BALANCE else CHAMPS_GRAND_LIVRE
        for champ in champs:
            self.fields[champ] = forms.ChoiceField(
                label=LIBELLES_CHAMPS.get(champ, champ), choices=choix, required=False,
                initial=str(correspondance[champ]) if champ in correspondance else "",
            )

    def correspondance(self):
        return {k: int(v) for k, v in self.cleaned_data.items() if k != "ligne_entete" and v not in (None, "")}


class ValeurLiasseForm(forms.ModelForm):
    class Meta:
        model = ValeurLiasse
        fields = ["montant", "montant_n1", "confirme"]
