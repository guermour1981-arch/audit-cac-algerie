from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render

from controles.moteur import executer, fmt
from dossiers.models import Mission

from . import analytique
from . import seuil as calcul
from .forms import SeuilForm
from .models import SeuilSignification


@login_required
def seuil(request, mission_pk):
    mission = get_object_or_404(Mission.objects.select_related("entite"), pk=mission_pk)
    balance = list(mission.balance.all())
    montants = calcul.montants_des_bases(balance)
    instance = SeuilSignification.objects.filter(mission=mission).first()
    suggestion = calcul.base_suggeree(mission.entite, balance)
    initial = {} if instance else {
        "base": suggestion, "taux": calcul.BASES[suggestion].taux_defaut,
    }
    form = SeuilForm(request.POST or None, instance=instance, initial=initial, montants=montants)
    if request.method == "POST" and form.is_valid():
        obj = form.save(commit=False)
        obj.mission = mission
        obj.montant_base = form.cleaned_data["montant_base"]
        obj.etabli_par = request.user
        obj.save()
        if obj.taux_hors_fourchette:
            b = obj.definition_base
            messages.warning(
                request,
                f"Taux de {obj.taux} % hors de la fourchette usuelle ({b.taux_min} à {b.taux_max} %) "
                "pour cette base : vérifiez que la justification l'explique.",
            )
        executer(mission)
        messages.success(request, f"Seuil de signification enregistré : {fmt(obj.seuil_global)}. Contrôles relancés.")
        return redirect("planification:seuil", mission_pk=mission.pk)
    ecart_base = None
    if instance and instance.base in montants and montants[instance.base] != instance.montant_base:
        ecart_base = montants[instance.base]
    return render(request, "planification/seuil.html", {
        "mission": mission,
        "form": form,
        "seuil": instance,
        "bases": calcul.tableau_des_bases(balance),
        "suggestion": calcul.BASES[suggestion],
        "ecart_base": ecart_base,
        "a_une_balance": bool(balance),
        "fourchette_planification": (calcul.PLANIFICATION_MIN, calcul.PLANIFICATION_MAX),
        "fourchette_negligeable": (calcul.NEGLIGEABLE_MIN, calcul.NEGLIGEABLE_MAX),
    })


@login_required
def revue_analytique(request, mission_pk):
    mission = get_object_or_404(Mission.objects.select_related("entite", "mission_precedente"), pk=mission_pk)
    balance = list(mission.balance.all())
    instance = SeuilSignification.objects.filter(mission=mission).first()
    lignes, source = analytique.comparatif(mission, balance) if balance else ([], "aucune")
    significatives = {l.code for l in analytique.variations_significatives(lignes, instance)}
    anomalies = {
        a.cle.split(":", 1)[1]: a
        for a in mission.anomalies.filter(controle="ANALYTIQUE", toujours_presente=True)
    }
    return render(request, "planification/revue_analytique.html", {
        "mission": mission,
        "seuil": instance,
        "source": source,
        "bilan": [(l, l.code in significatives, anomalies.get(l.code)) for l in lignes if l.bilan],
        "resultat": [(l, l.code in significatives, anomalies.get(l.code)) for l in lignes if not l.bilan],
        "ratios": analytique.ratios(mission, balance) if balance else [],
        "nb_a_expliquer": sum(1 for a in anomalies.values() if a.ouverte),
    })
