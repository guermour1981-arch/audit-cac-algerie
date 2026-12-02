from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from controles.moteur import executer
from dossiers.models import Mission

from . import lecture
from .forms import CorrespondanceForm, ImportForm, ValeurLiasseForm
from .liasse import POSTES
from .models import Import, ValeurLiasse
from .services import CorrespondanceRequise, importer


@login_required
@require_POST
def import_ajouter(request, mission_pk):
    mission = get_object_or_404(Mission, pk=mission_pk)
    form = ImportForm(request.POST, request.FILES)
    if not form.is_valid():
        for erreurs in form.errors.values():
            for e in erreurs:
                messages.error(request, e)
        return redirect(mission)
    fichier = form.cleaned_data["fichier"]
    imp = Import.objects.create(
        mission=mission, type_fichier=form.cleaned_data["type_fichier"], fichier=fichier,
        nom_original=fichier.name, importe_par=request.user,
    )
    try:
        importer(imp)
    except CorrespondanceRequise as exc:
        messages.warning(request, f"Colonnes à préciser : {exc}")
        return redirect("comptabilite:correspondance", pk=imp.pk)
    except lecture.ErreurLecture as exc:
        messages.error(request, f"Import impossible : {exc}")
        return redirect(mission)
    messages.success(request, imp.message)
    return redirect(mission)


@login_required
def correspondance(request, pk):
    imp = get_object_or_404(Import.objects.select_related("mission"), pk=pk)
    lignes = lecture.lire_lignes(imp.fichier.path, imp.nom_original)
    try:
        index, corr = lecture.detecter_entete(lignes, imp.type_fichier)
    except lecture.ErreurLecture:
        index, corr = 0, {}
    if request.method == "POST":
        index = max(int(request.POST.get("ligne_entete", 1)) - 1, 0)
    entetes = lecture.libelles_entete(lignes, min(index, len(lignes) - 1))
    form = CorrespondanceForm(
        request.POST or None, type_fichier=imp.type_fichier, entetes=entetes, correspondance=corr, ligne_entete=index,
    )
    if request.method == "POST" and form.is_valid():
        try:
            importer(imp, correspondance=form.correspondance(), ligne_entete=form.cleaned_data["ligne_entete"] - 1)
        except (CorrespondanceRequise, lecture.ErreurLecture) as exc:
            messages.error(request, str(exc))
        else:
            messages.success(request, imp.message + " Correspondance mémorisée pour ce client.")
            return redirect(imp.mission)
    apercu = lignes[index: index + 8]
    return render(request, "comptabilite/correspondance.html", {"imp": imp, "form": form, "apercu": apercu})


@login_required
def balance(request, mission_pk):
    mission = get_object_or_404(Mission, pk=mission_pk)
    filtre = request.GET.get("compte", "").strip()
    lignes = mission.balance.all()
    if filtre:
        lignes = lignes.filter(compte__startswith=filtre)
    return render(request, "comptabilite/balance.html", {"mission": mission, "lignes": lignes[:2000], "filtre": filtre})


@login_required
def liasse_poste(request, mission_pk, poste):
    mission = get_object_or_404(Mission, pk=mission_pk)
    if poste not in POSTES:
        return redirect(mission)
    valeur = ValeurLiasse.objects.filter(mission=mission, poste=poste).first() or ValeurLiasse(
        mission=mission, poste=poste, libelle=POSTES[poste][0], methode=ValeurLiasse.Methode.MANUEL,
    )
    form = ValeurLiasseForm(request.POST or None, instance=valeur)
    if request.method == "POST" and form.is_valid():
        v = form.save(commit=False)
        if form.has_changed() and "montant" in form.changed_data:
            v.methode = ValeurLiasse.Methode.MANUEL
            v.confiance = 1.0
        v.save()
        executer(mission)
        messages.success(request, f"{POSTES[poste][0]} enregistré.")
        return redirect(mission)
    return render(request, "formulaire.html", {
        "form": form, "titre": f"Liasse fiscale – {POSTES[poste][0]}",
        "aide": f"Lu : « {valeur.libelle} » (page {valeur.page or '—'})" if valeur.pk else "Saisie manuelle.",
    })
