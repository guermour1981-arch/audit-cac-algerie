from decimal import Decimal

from django import forms

from .models import Ajustement, FeuilleTravail, Seuil


class SeuilForm(forms.ModelForm):
    class Meta:
        model = Seuil
        fields = ["base", "montant_base", "taux", "taux_execution", "taux_insignifiant", "seuil_variation_pct", "justification"]
        widgets = {"justification": forms.Textarea(attrs={"rows": 4})}
        help_texts = {
            "montant_base": "Pré-rempli depuis la balance. Une correction manuelle reste tracée.",
            "justification": "Obligatoire (NAA 320) : pourquoi cette base et ce taux, au regard des utilisateurs des comptes et des risques.",
        }

    def clean_taux(self):
        taux = self.cleaned_data["taux"]
        if not Decimal("0") < taux <= Decimal("20"):
            raise forms.ValidationError("Le taux doit être compris entre 0 et 20 %.")
        return taux

    def clean_taux_execution(self):
        taux = self.cleaned_data["taux_execution"]
        if not Decimal("10") <= taux <= Decimal("100"):
            raise forms.ValidationError("Le seuil d'exécution doit représenter entre 10 et 100 % du seuil de signification.")
        return taux

    def clean_taux_insignifiant(self):
        taux = self.cleaned_data["taux_insignifiant"]
        if not Decimal("0") < taux <= Decimal("20"):
            raise forms.ValidationError("Le seuil des anomalies insignifiantes doit être compris entre 0 et 20 % du seuil.")
        return taux

    def clean_seuil_variation_pct(self):
        taux = self.cleaned_data["seuil_variation_pct"]
        if not Decimal("0") <= taux <= Decimal("1000"):
            raise forms.ValidationError("Valeur hors limites.")
        return taux


class FeuilleForm(forms.ModelForm):
    class Meta:
        model = FeuilleTravail
        fields = ["statut", "travaux", "conclusion"]
        widgets = {"travaux": forms.Textarea(attrs={"rows": 6}), "conclusion": forms.Textarea(attrs={"rows": 4})}
        help_texts = {
            "travaux": "Procédures mises en œuvre, échantillons, pièces examinées, personnes rencontrées.",
            "conclusion": "Obligatoire pour terminer la feuille.",
        }

    def __init__(self, *args, anomalies_ouvertes=0, **kwargs):
        super().__init__(*args, **kwargs)
        self.anomalies_ouvertes = anomalies_ouvertes

    def clean(self):
        donnees = super().clean()
        if donnees.get("statut") == FeuilleTravail.Statut.TERMINEE:
            if not (donnees.get("conclusion") or "").strip():
                self.add_error("conclusion", "Rédigez une conclusion avant de terminer la feuille.")
            if self.anomalies_ouvertes:
                self.add_error(
                    "statut",
                    f"{self.anomalies_ouvertes} anomalie(s) de cette section restent ouvertes : "
                    "justifiez-les ou proposez un ajustement avant de terminer.",
                )
        return donnees


class AjustementForm(forms.ModelForm):
    class Meta:
        model = Ajustement
        fields = ["libelle", "nature", "compte_debit", "compte_credit", "montant", "section_dossier", "anomalie", "statut", "commentaire"]
        widgets = {"commentaire": forms.Textarea(attrs={"rows": 2})}

    def __init__(self, *args, mission=None, **kwargs):
        super().__init__(*args, **kwargs)
        if mission is not None:
            self.fields["anomalie"].queryset = mission.anomalies.filter(toujours_presente=True)
        self.fields["anomalie"].required = False

    def clean_montant(self):
        montant = self.cleaned_data["montant"]
        if montant <= 0:
            raise forms.ValidationError("Le montant doit être positif : le sens est donné par les comptes débité et crédité.")
        return montant

    def clean(self):
        d = super().clean()
        if d.get("compte_debit") and d.get("compte_debit") == d.get("compte_credit"):
            self.add_error("compte_credit", "Les comptes débité et crédité doivent être différents.")
        return d
