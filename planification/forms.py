from django import forms

from .models import SeuilSignification


class SeuilForm(forms.ModelForm):
    montant_base = forms.DecimalField(
        label="Montant de la base (DA)", required=False, max_digits=18, decimal_places=2,
        help_text="Laisser vide pour reprendre le montant calculé depuis la balance de clôture.",
    )

    class Meta:
        model = SeuilSignification
        fields = ["base", "montant_base", "taux", "taux_planification", "taux_negligeable",
                  "variation_significative", "justification"]
        widgets = {"justification": forms.Textarea(attrs={"rows": 4, "cols": 80})}

    def __init__(self, *args, montants=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.montants = montants or {}
        # Une base reprise de la balance est recalculée à chaque enregistrement.
        if self.instance.pk and self.montants.get(self.instance.base) == self.instance.montant_base:
            self.initial["montant_base"] = None

    def clean(self):
        donnees = super().clean()
        base = donnees.get("base")
        if base and donnees.get("montant_base") is None:
            if base not in self.montants:
                self.add_error("montant_base", "Aucune balance importée : saisissez le montant de la base.")
            else:
                donnees["montant_base"] = self.montants[base]
        if donnees.get("montant_base") is not None and donnees["montant_base"] <= 0:
            self.add_error("montant_base", "La base doit être strictement positive.")
        return donnees
