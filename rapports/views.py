from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.files.base import ContentFile
from django.http import Http404, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.text import slugify
from django.views.decorators.http import require_POST

from dossiers.models import Cabinet, Mission, PieceDossier

from . import documents, export, redaction
from .langues import LANGUES, NOMS
from .forms import (ConventionForm, ParagrapheForm, ParametresGeneralForm, ParametresLettreForm, ParametresSpecialForm,
                    QuestionCleForm)
from .models import ConventionReglementee, ParagrapheComplementaire, QuestionCle, Rapport

TYPES = {t.value: t for t in Rapport.Type}
# Archivage du PDF : rapports au dossier permanent (RCb, RCc), lettres au dossier du commissaire aux comptes.
REFERENCE_DOSSIER = {"general": ("PG", "RCb"), "special": ("PG", "RCc"),
                     **{t.value: ("CAC", ref) for t, ref in documents.REFERENCES.items()}}
FORMULAIRES = {"general": ParametresGeneralForm, "special": ParametresSpecialForm}


def _rapport(mission_pk, type_):
    if type_ not in TYPES:
        raise Http404("Type de rapport inconnu")
    mission = get_object_or_404(Mission.objects.select_related("entite"), pk=mission_pk)
    type_ = TYPES[type_]
    if type_ in (Rapport.Type.GENERAL, Rapport.Type.SPECIAL):
        defauts = {"destinataire": redaction.destinataire_par_defaut(mission.entite),
                   "inclure_questions_cles": mission.entite.cotee}
    else:
        defauts = {"destinataire": documents.destinataire_par_defaut(type_, mission.entite, Cabinet.objects.first())}
        if type_ == Rapport.Type.AFFIRMATION:
            general = Rapport.objects.filter(mission=mission, type=Rapport.Type.GENERAL).first()
            defauts["date_rapport"] = general.date_rapport if general else None
    rapport, _ = Rapport.objects.get_or_create(mission=mission, type=type_, defaults=defauts)
    return rapport


def _url(rapport, code="fr"):
    from django.urls import reverse

    url = reverse("rapports:rapport", args=[rapport.mission_id, rapport.type])
    return url if code == "fr" else f"{url}?langue={code}"


def _langue(request, rapport=None):
    if rapport is not None and rapport.est_lettre:
        return "fr"
    code = request.GET.get("langue") or request.POST.get("langue") or "fr"
    return code if code in LANGUES else "fr"


@login_required
def rapport(request, mission_pk, type_):
    r = _rapport(mission_pk, type_)
    code = _langue(request, r)
    form = FORMULAIRES.get(r.type, ParametresLettreForm)(request.POST or None, instance=r)
    if request.method == "POST":
        if form.is_valid():
            form.save()
            messages.success(request, "Paramètres enregistrés.")
            return redirect(_url(r, code))
    cabinet = Cabinet.objects.first()
    L = LANGUES[code]
    contexte = {
        "rapport": r, "mission": r.mission, "form": form, "cabinet": cabinet,
        "sections": redaction.sections(r, code),
        "destinataire": redaction.destinataire(r, L),
        "langue": code, "langues": NOMS.items(), "rtl": L.RTL,
        "blocages": redaction.blocages(r, cabinet),
        "avertissements": redaction.avertissements(r, code),
        "pdf_disponible": bool(export.soffice()),
        "reference": REFERENCE_DOSSIER[r.type][1],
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
    elif r.type == Rapport.Type.SPECIAL:
        contexte.update({"conventions": r.mission.conventions.all(), "convention_form": ConventionForm()})
    else:
        contexte["nc"] = redaction.anomalies_non_corrigees(r.mission)
    return render(request, "rapports/rapport.html", contexte)


@login_required
@require_POST
def textes(request, mission_pk, type_):
    r = _rapport(mission_pk, type_)
    code = _langue(request, r)
    tous = {k: dict(v) for k, v in (r.textes or {}).items() if isinstance(v, dict)}
    retouches = tous.get(code, {})
    if "retablir" in request.POST:
        section = request.POST["retablir"]
        retouches = {k: v for k, v in retouches.items() if k != section} if section else {}
        message = "Texte proposé rétabli." if section else "Tous les textes proposés sont rétablis pour cette langue."
    else:
        champs = [s for s in redaction.sections(r, code) if s.modifiable]
        if code != "fr":
            L = LANGUES[code]
            champs.append(redaction.Section("destinataire", "", redaction.destinataire_par_defaut(r.mission.entite, L)))
        for s in champs:
            valeur = request.POST.get(f"texte_{s.code}")
            if valeur is None:
                continue
            valeur = valeur.replace("\r\n", "\n").strip()
            propose = getattr(s, "propose", s.texte).strip()
            if valeur and valeur != propose:
                retouches[s.code] = valeur
            else:
                retouches.pop(s.code, None)
        message = "Textes enregistrés."
    tous[code] = retouches
    r.textes = {k: v for k, v in tous.items() if v}
    r.save()
    messages.success(request, message)
    return redirect(f"{_url(r, code)}#textes")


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
    code = _langue(request, r)
    if format_ not in ("docx", "pdf"):
        raise Http404
    cabinet = Cabinet.objects.first()
    bloque = redaction.blocages(r, cabinet)
    if bloque:
        for b in bloque:
            messages.error(request, b)
        return redirect(_url(r, code))
    contenu = export.docx(r, cabinet, code)
    genre = "lettre" if r.est_lettre else "rapport"
    nom = f"{slugify(r.mission.entite.raison_sociale)}-{r.mission.annee}-{genre}-{type_}" + ("" if r.est_lettre else f"-{code}")
    if format_ == "docx":
        reponse = HttpResponse(contenu, content_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document")
        reponse["Content-Disposition"] = f'attachment; filename="{nom}.docx"'
        return reponse
    try:
        contenu_pdf = export.pdf(contenu)
    except export.ConversionImpossible as exc:
        messages.error(request, str(exc))
        return redirect(_url(r, code))
    # Archivage de la version définitive au dossier (RCb, RCc ; lettres en C04, C14, C17).
    dossier, reference = REFERENCE_DOSSIER[type_]
    langue = "" if r.est_lettre else f"{NOMS[code]}, "
    piece = PieceDossier(
        entite=r.mission.entite, mission=r.mission, dossier=dossier, reference=reference,
        titre=f"{r.get_type_display()} – exercice {r.mission.annee} ({langue}PDF)", date_mise_a_jour=r.date_rapport,
        ajoute_par=request.user,
    )
    piece.fichier.save(f"{nom}.pdf", ContentFile(contenu_pdf), save=True)
    reponse = HttpResponse(contenu_pdf, content_type="application/pdf")
    reponse["Content-Disposition"] = f'attachment; filename="{nom}.pdf"'
    return reponse
