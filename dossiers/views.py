from collections import Counter

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render

from comptabilite.etats import agreger
from comptabilite.forms import ImportForm
from comptabilite.liasse import POSTES
from planification.models import SeuilSignification

from .forms import CabinetForm, EntiteForm, MissionForm, PieceForm
from .models import Cabinet, Entite, Mission
from .referentiel import DOSSIERS


@login_required
def accueil(request):
    entites = Entite.objects.prefetch_related("missions").all()
    return render(request, "dossiers/accueil.html", {"entites": entites, "cabinet": Cabinet.objects.first()})


@login_required
def cabinet(request):
    instance = Cabinet.objects.first()
    form = CabinetForm(request.POST or None, request.FILES or None, instance=instance)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Identité du cabinet enregistrée.")
        return redirect("dossiers:accueil")
    return render(request, "formulaire.html", {"form": form, "titre": "Identité du cabinet"})


@login_required
def entite_creer(request):
    form = EntiteForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        entite = form.save()
        messages.success(request, "Entité créée.")
        return redirect(entite)
    return render(request, "formulaire.html", {"form": form, "titre": "Nouvelle entité contrôlée"})


@login_required
def entite_modifier(request, pk):
    entite = get_object_or_404(Entite, pk=pk)
    form = EntiteForm(request.POST or None, instance=entite)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Entité mise à jour.")
        return redirect(entite)
    return render(request, "formulaire.html", {"form": form, "titre": f"Modifier {entite}"})


@login_required
def entite(request, pk):
    entite = get_object_or_404(Entite, pk=pk)
    pieces = entite.pieces.filter(mission__isnull=True)
    return render(request, "dossiers/entite.html", {
        "entite": entite,
        "missions": entite.missions.all(),
        "pieces": pieces,
        "piece_form": PieceForm(),
    })


@login_required
def mission_creer(request, entite_pk):
    entite = get_object_or_404(Entite, pk=entite_pk)
    form = MissionForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        mission = form.save(commit=False)
        mission.entite = entite
        mission.save()
        messages.success(request, "Mission créée.")
        return redirect(mission)
    return render(request, "formulaire.html", {"form": form, "titre": f"Nouvelle mission – {entite}"})


@login_required
def mission_modifier(request, pk):
    mission = get_object_or_404(Mission, pk=pk)
    form = MissionForm(request.POST or None, instance=mission)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Mission mise à jour.")
        return redirect(mission)
    return render(request, "formulaire.html", {"form": form, "titre": f"Modifier la mission – {mission}"})


@login_required
def mission(request, pk):
    mission = get_object_or_404(Mission.objects.select_related("entite", "mission_precedente"), pk=pk)
    balance = list(mission.balance.all())
    agregats = agreger(balance) if balance else None
    anomalies = list(mission.anomalies.all())
    ouvertes = [a for a in anomalies if a.ouverte]
    liasse = []
    reconstitue = {}
    if agregats:
        from comptabilite.etats import correspondance_liasse

        reconstitue = correspondance_liasse(agregats)
    valeurs = {v.poste: v for v in mission.liasse.all()}
    for code, (libelle, _) in POSTES.items():
        v = valeurs.get(code)
        balance_val = reconstitue.get(code)
        liasse.append({
            "code": code, "libelle": libelle, "valeur": v, "balance": balance_val,
            "ecart": (v.montant - balance_val) if v and v.montant is not None and balance_val is not None else None,
        })
    pieces_par_ref = Counter(mission.pieces.values_list("reference", flat=True))
    return render(request, "dossiers/mission.html", {
        "mission": mission,
        "imports": mission.imports.all()[:20],
        "nb_balance": len(balance),
        "nb_ecritures": mission.ecritures.count(),
        "agregats": agregats,
        "liasse": liasse,
        "anomalies": anomalies,
        "nb_ouvertes": len(ouvertes),
        "nb_bloquantes": sum(1 for a in ouvertes if a.gravite == "bloquante"),
        "derniere_execution": mission.executions.first(),
        "seuil": SeuilSignification.objects.filter(mission=mission).first(),
        "nb_variations": sum(1 for a in ouvertes if a.controle == "ANALYTIQUE"),
        "import_form": ImportForm(),
        "piece_form": PieceForm(),
        "pieces": mission.pieces.all(),
        "dossiers": [
            (code, titre, [(ref, des, cadre, pieces_par_ref.get(ref, 0)) for ref, des, cadre in entrees])
            for code, (titre, entrees) in DOSSIERS.items() if code in {"AR", "CAC"}
        ],
    })


@login_required
def piece_ajouter(request, entite_pk, mission_pk=None):
    entite = get_object_or_404(Entite, pk=entite_pk)
    mission = get_object_or_404(Mission, pk=mission_pk, entite=entite) if mission_pk else None
    form = PieceForm(request.POST or None, request.FILES or None)
    if request.method == "POST" and form.is_valid():
        piece = form.save(commit=False)
        code, ref = form.cleaned_data["reference"].split("|", 1)
        piece.dossier, piece.reference = code, ref
        if not piece.titre:
            piece.titre = dict(form.fields["reference"].choices).get(form.cleaned_data["reference"], ref)
        piece.entite, piece.mission, piece.ajoute_par = entite, mission, request.user
        piece.save()
        messages.success(request, f"Pièce {ref} ajoutée.")
    else:
        messages.error(request, "Pièce non ajoutée : vérifiez le formulaire.")
    return redirect(mission or entite)
