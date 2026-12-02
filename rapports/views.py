from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.files.base import ContentFile
from django.http import Http404, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.text import slugify
from django.views.decorators.http import require_POST

from dossiers.models import Cabinet, Mission, PieceDossier

from . import export, redaction
from .forms import ConventionForm, ParagrapheForm, ParametresGeneralForm, ParametresSpecialForm, QuestionCleForm
from .models import ConventionReglementee, ParagrapheComplementaire, QuestionCle, Rapport

TYPES = {"general": Rapport.Type.GENERAL, "special": Rapport.Type.SPECIAL}
REFERENCE_DOSSIER = {"general": "RCb", "special": "RCc"}


def _rapport(mission_pk, type_):
    if type_ not in TYPES:
        raise Http404("Type de rapport inconnu")
    mission = get_object_or_404(Mission.objects.select_related("entite"), pk=mission_pk)
    rapport, _ = Rapport.objects.get_or_create(
        mission=mission, type=TYPES[type_],
        defaults={"destinataire": redaction.destinataire_par_defaut(mission.entite),
                  "inclure_questions_cles": mission.entite.cotee},
    )
    return rapport


def _url(rapport):
    from django.urls import reverse

    return reverse("rapports:rapport", args=[rapport.mission_id, rapport.type])


@login_required
def rapport(request, mission_pk, type_):
    r = _rapport(mission_pk, type_)
    Form = ParametresGeneralForm if r.type == Rapport.Type.GENERAL else ParametresSpecialForm
    form = Form(request.POST or None, instance=r)
    if request.method == "POST":
        if form.is_valid():
            form.save()
            messages.success(request, "Paramètres du rapport enregistrés.")
            return redirect(_url(r))
    cabinet = Cabinet.objects.first()
    contexte = {
        "rapport": r, "mission": r.mission, "form": form, "cabinet": cabinet,
        "sections": redaction.sections(r),
        "blocages": redaction.blocages(r, cabinet),
        "avertissements": redaction.avertissements(r),
        "pdf_disponible": bool(export.soffice()),
    }
    if r.type == Rapport.Type.GENERAL:
        nc = redaction.anomalies_non_corrigees(r.mission)
        significatif = nc["depasse_seuil"] or bool(nc["bloquantes"])
        contexte.update({
            "nc": nc,
            "proposition": Rapport.Opinion(redaction.proposer_opinion(
                significatif or bool(r.nature_modification), r.nature_modification or Rapport.Nature.ANOMALIES, r.incidence_diffuse,
            )).label,
            "significatif": significatif,
            "question_form": QuestionCleForm(),
            "paragraphe_form": ParagrapheForm(),
        })
    else:
        contexte.update({"conventions": r.mission.conventions.all(), "convention_form": ConventionForm()})
    return render(request, "rapports/rapport.html", contexte)


@login_required
@require_POST
def textes(request, mission_pk, type_):
    r = _rapport(mission_pk, type_)
    if "retablir" in request.POST:
        code = request.POST["retablir"]
        r.textes = {k: v for k, v in r.textes.items() if k != code} if code else {}
        r.save()
        messages.success(request, "Texte proposé rétabli." if code else "Tous les textes proposés sont rétablis.")
        return redirect(_url(r))
    modifies = dict(r.textes)
    for s in redaction.sections(r):
        if not s.modifiable:
            continue
        valeur = request.POST.get(f"texte_{s.code}")
        if valeur is None:
            continue
        valeur = valeur.replace("\r\n", "\n").strip()
        if valeur and valeur != s.propose.strip():
            modifies[s.code] = valeur
        else:
            modifies.pop(s.code, None)
    r.textes = modifies
    r.save()
    messages.success(request, "Textes enregistrés.")
    return redirect(f"{_url(r)}#textes")


@login_required
@require_POST
def question_ajouter(request, mission_pk):
    r = _rapport(mission_pk, "general")
    form = QuestionCleForm(request.POST)
    if form.is_valid():
        q = form.save(commit=False)
        q.rapport = r
        q.save()
        messages.success(request, "Question clé ajoutée.")
    else:
        for erreurs in form.errors.values():
            for e in erreurs:
                messages.error(request, e)
    return redirect(f"{_url(r)}#questions")


@login_required
@require_POST
def paragraphe_ajouter(request, mission_pk):
    r = _rapport(mission_pk, "general")
    form = ParagrapheForm(request.POST)
    if form.is_valid():
        p = form.save(commit=False)
        p.rapport = r
        p.save()
        messages.success(request, f"{p.get_type_display()} ajouté.")
    else:
        messages.error(request, "Paragraphe non ajouté : le texte est obligatoire.")
    return redirect(f"{_url(r)}#paragraphes")


@login_required
@require_POST
def convention_ajouter(request, mission_pk):
    r = _rapport(mission_pk, "special")
    form = ConventionForm(request.POST)
    if form.is_valid():
        c = form.save(commit=False)
        c.mission = r.mission
        c.save()
        messages.success(request, "Convention ajoutée.")
    else:
        messages.error(request, "Convention non ajoutée : personne intéressée, qualité et objet sont obligatoires.")
    return redirect(f"{_url(r)}#conventions")


@login_required
@require_POST
def supprimer(request, mission_pk, quoi, pk):
    modeles = {
        "question": (QuestionCle, "rapport__mission_id", "general"),
        "paragraphe": (ParagrapheComplementaire, "rapport__mission_id", "general"),
        "convention": (ConventionReglementee, "mission_id", "special"),
    }
    if quoi not in modeles:
        raise Http404
    modele, champ, type_ = modeles[quoi]
    get_object_or_404(modele, pk=pk, **{champ: mission_pk}).delete()
    messages.success(request, "Élément supprimé.")
    return redirect(_url(_rapport(mission_pk, type_)))


@login_required
def exporter(request, mission_pk, type_, format_):
    r = _rapport(mission_pk, type_)
    if format_ not in ("docx", "pdf"):
        raise Http404
    cabinet = Cabinet.objects.first()
    bloque = redaction.blocages(r, cabinet)
    if bloque:
        for b in bloque:
            messages.error(request, b)
        return redirect(_url(r))
    contenu = export.docx(r, cabinet)
    nom = f"{slugify(r.mission.entite.raison_sociale)}-{r.mission.annee}-rapport-{type_}"
    if format_ == "docx":
        reponse = HttpResponse(contenu, content_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document")
        reponse["Content-Disposition"] = f'attachment; filename="{nom}.docx"'
        return reponse
    try:
        contenu_pdf = export.pdf(contenu)
    except export.ConversionImpossible as exc:
        messages.error(request, str(exc))
        return redirect(_url(r))
    # Archivage de la version définitive au dossier (RCb rapport général, RCc autres rapports).
    piece = PieceDossier(
        entite=r.mission.entite, mission=r.mission, dossier="PG", reference=REFERENCE_DOSSIER[type_],
        titre=f"{r.get_type_display()} – exercice {r.mission.annee} (PDF)", date_mise_a_jour=r.date_rapport,
        ajoute_par=request.user,
    )
    piece.fichier.save(f"{nom}.pdf", ContentFile(contenu_pdf), save=True)
    reponse = HttpResponse(contenu_pdf, content_type="application/pdf")
    reponse["Content-Disposition"] = f'attachment; filename="{nom}.pdf"'
    return reponse
