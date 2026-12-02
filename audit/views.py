from decimal import Decimal

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render

from controles.models import Anomalie
from controles.moteur import executer
from dossiers.models import Mission
from dossiers.referentiel import DOSSIER_ANNUEL

from . import calculs
from .forms import FeuilleForm, SeuilForm
from .models import FeuilleTravail, Seuil

SECTIONS = {ref: titre for ref, titre, _ in DOSSIER_ANNUEL}


def _balances(mission):
    balance = list(mission.balance.all())
    balance_n1 = list(mission.mission_precedente.balance.all()) if mission.mission_precedente_id else []
    return balance, balance_n1


def _seuil(mission):
    try:
        return mission.seuil
    except Seuil.DoesNotExist:
        return None


def base_proposee(bases):
    """Résultat avant impôt s'il est bénéficiaire et significatif, sinon chiffre d'affaires, sinon total du bilan."""
    rai, ca = bases.get("resultat_avant_impot"), bases.get("chiffre_affaires")
    if rai and rai > 0 and (not ca or rai >= ca * Decimal("0.01")):
        return "resultat_avant_impot"
    if ca and ca > 0:
        return "chiffre_affaires"
    return "total_actif"


@login_required
def seuil(request, mission_pk):
    mission = get_object_or_404(Mission.objects.select_related("entite"), pk=mission_pk)
    balance, _ = _balances(mission)
    bases = calculs.montants_de_base(balance)
    instance = _seuil(mission)
    initial = {}
    if instance is None:
        code = base_proposee(bases) if bases else "chiffre_affaires"
        initial = {"base": code, "montant_base": bases.get(code), "taux": calculs.BASES[code][3]}
    form = SeuilForm(request.POST or None, instance=instance, initial=initial)
    if request.method == "POST" and form.is_valid():
        obj = form.save(commit=False)
        obj.mission = mission
        obj.base_calculee = bases.get(obj.base)
        obj.fixe_par = request.user
        obj.save()
        executer(mission)
        messages.success(request, "Seuil de signification enregistré ; revue analytique relancée.")
        return redirect("audit:revue", mission_pk=mission.pk)
    code_affiche = form["base"].value() or "resultat_avant_impot"
    montant_affiche = instance.montant_base if instance else bases.get(code_affiche)
    return render(request, "audit/seuil.html", {
        "mission": mission,
        "form": form,
        "seuil": instance,
        "bases": [
            {"code": code, "libelle": v[0], "montant": bases.get(code), "bas": v[1], "haut": v[2], "propose": v[3], "note": v[4]}
            for code, v in calculs.BASES.items()
        ],
        "alertes": calculs.alertes_base(code_affiche, montant_affiche, bases),
        "taux_execution": calculs.TAUX_EXECUTION,
        "taux_insignifiant": calculs.TAUX_INSIGNIFIANT,
        "sans_balance": not balance,
    })


@login_required
def revue(request, mission_pk):
    mission = get_object_or_404(Mission.objects.select_related("entite", "mission_precedente"), pk=mission_pk)
    balance, balance_n1 = _balances(mission)
    s = _seuil(mission)
    sections, source_n1 = calculs.revue_analytique(
        balance, balance_n1, s.seuil_execution if s else None, s.seuil_variation_pct if s else Decimal("20"),
    )
    return render(request, "audit/revue.html", {
        "mission": mission,
        "seuil": s,
        "sections": sections,
        "source_n1": source_n1,
        "ratios": calculs.ratios_compares(balance, balance_n1),
        "a_n1": bool(balance_n1),
        "nb_significatives": sum(x.nb_significatives for x in sections),
    })


@login_required
def feuille(request, mission_pk, section):
    mission = get_object_or_404(Mission.objects.select_related("entite"), pk=mission_pk)
    if section not in SECTIONS:
        raise Http404("Section inconnue")
    obj = FeuilleTravail.objects.filter(mission=mission, section=section).first() or FeuilleTravail(mission=mission, section=section)
    anomalies = list(mission.anomalies.filter(section_dossier=section))
    ouvertes = sum(1 for a in anomalies if a.ouverte)
    form = FeuilleForm(request.POST or None, instance=obj, anomalies_ouvertes=ouvertes)
    if request.method == "POST" and form.is_valid():
        f = form.save(commit=False)
        f.modifie_par = request.user
        f.save()
        messages.success(request, f"Feuille {section} enregistrée.")
        return redirect(f"{mission.get_absolute_url()}#feuilles")
    balance, balance_n1 = _balances(mission)
    s = _seuil(mission)
    sections, source_n1 = calculs.revue_analytique(
        balance, balance_n1, s.seuil_execution if s else None, s.seuil_variation_pct if s else Decimal("20"),
    )
    revue_section = next((x for x in sections if x.reference == section), None)
    return render(request, "audit/feuille.html", {
        "mission": mission,
        "section": section,
        "titre_section": SECTIONS[section],
        "feuille": obj,
        "form": form,
        "seuil": s,
        "revue": revue_section,
        "source_n1": source_n1,
        "anomalies": anomalies,
        "nb_ouvertes": ouvertes,
        "pieces": mission.pieces.filter(reference=section),
    })


def tableau_feuilles(mission):
    """Une ligne par section du dossier annuel, pour la page de la mission."""
    feuilles = {f.section: f for f in mission.feuilles.all()}
    ouvertes = {}
    for a in mission.anomalies.filter(statut=Anomalie.Statut.OUVERTE, toujours_presente=True).exclude(section_dossier=""):
        ouvertes[a.section_dossier] = ouvertes.get(a.section_dossier, 0) + 1
    lignes = []
    for ref, titre, _ in DOSSIER_ANNUEL:
        f = feuilles.get(ref)
        lignes.append({
            "ref": ref, "titre": titre, "feuille": f,
            "statut": f.get_statut_display() if f else FeuilleTravail.Statut.A_FAIRE.label,
            "code_statut": f.statut if f else FeuilleTravail.Statut.A_FAIRE,
            "ouvertes": ouvertes.get(ref, 0),
        })
    return lignes
