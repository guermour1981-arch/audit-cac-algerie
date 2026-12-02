from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from dossiers.models import Mission

from .models import Anomalie
from .moteur import executer, marquer_traitee


@login_required
@require_POST
def relancer(request, mission_pk):
    mission = get_object_or_404(Mission, pk=mission_pk)
    executer(mission)
    messages.success(request, "Contrôles relancés.")
    return redirect(mission)


@login_required
def anomalie(request, pk):
    obj = get_object_or_404(Anomalie.objects.select_related("mission"), pk=pk)
    if request.method == "POST":
        statut = request.POST.get("statut")
        justification = request.POST.get("justification", "").strip()
        if statut not in Anomalie.Statut.values:
            messages.error(request, "Statut inconnu.")
        elif statut != Anomalie.Statut.OUVERTE and not justification:
            messages.error(request, "Une justification est obligatoire pour clore une anomalie.")
        else:
            marquer_traitee(obj, statut, justification, request.user)
            messages.success(request, "Anomalie mise à jour.")
            return redirect(f"{obj.mission.get_absolute_url()}#anomalies")
    return render(request, "controles/anomalie.html", {"a": obj, "statuts": Anomalie.Statut.choices})
