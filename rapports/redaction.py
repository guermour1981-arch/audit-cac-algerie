"""Rédaction des rapports du commissaire aux comptes, en français, en arabe et en anglais.

Structure du rapport général :
- partie 1 selon les NAA 700, 701, 705 et 706 (décision n° 212 du 18/11/2024 pour 701/705/706) ;
- partie 2 « vérifications et informations spécifiques » selon l'arrêté fixant le contenu des normes
  des rapports du commissaire aux comptes (pris en application du décret exécutif 11-202).

Libellés d'opinion : ceux de la NAA 705, avec en conclusion l'équivalent de l'arrêté
(certification sans réserve, avec réserve, refus de certifier).

Les formulations sont dans rapports/langues/{fr,ar,en}.py ; ce module décide quelles phrases
assembler et dans quel ordre. Les paragraphes « Responsabilités » restent à confronter à la NAA 700.
Chaque texte peut être retouché à l'écran, langue par langue, avant l'export.
"""
from dataclasses import dataclass
from decimal import Decimal

from comptabilite.etats import agreger

from .langues import langue as get_langue
from .models import ParagrapheComplementaire, Rapport

ZERO = Decimal("0")
OP = Rapport.Opinion
SARL = ("SARL", "EURL")  # articles 584 (gérance) et 585 (communication aux associés) ; pas de régime de conventions
FR = get_langue("fr")
fmt = FR.fmt
date_longue = FR.date_longue


def _carte(table, forme):
    return table.get(forme, table[""])


def organe(entite, L=FR):
    return _carte(L.ORGANE, entite.forme_juridique)


def destinataire_par_defaut(entite, L=FR):
    return _carte(L.DESTINATAIRE, entite.forme_juridique).format(nom=entite.raison_sociale)


# --- Chiffres clés ----------------------------------------------------------------------------

def chiffres_cles(mission):
    """Total du bilan et résultat net : liasse fiscale si saisie, sinon reconstitution depuis la balance."""
    liasse = {v.poste: v.montant for v in mission.liasse.all() if v.montant is not None}
    balance = list(mission.balance.all())
    a = agreger(balance) if balance else None
    total = liasse.get("TOTAL_ACTIF", a.total_actif if a else None)
    resultat = liasse.get("RESULTAT_NET", a.resultat if a else None)
    return {"total_bilan": total, "resultat": resultat}


def phrase_chiffres(chiffres, L=FR):
    total, resultat = chiffres["total_bilan"], chiffres["resultat"]
    if total is None or resultat is None:
        return ""
    return L.T["chiffres"].format(
        total=L.fmt(total), total_l=L.lettres(total), res=L.fmt(abs(resultat)), res_l=L.lettres(abs(resultat)),
        nature=L.T["beneficiaire" if resultat >= 0 else "deficitaire"],
    )


# --- Aide au choix de l'opinion (NAA 705) -------------------------------------------------------

def proposer_opinion(significatif, nature, diffus):
    if not significatif:
        return OP.SANS_RESERVE
    if nature == Rapport.Nature.LIMITATION:
        return OP.IMPOSSIBILITE if diffus else OP.AVEC_RESERVE
    return OP.DEFAVORABLE if diffus else OP.AVEC_RESERVE


def montant_retenu(ajustement):
    """Montant d'un ajustement non corrigé pris dans le cumul : son incidence sur le résultat, ou à défaut
    son montant (écriture entre comptes de bilan). Les reclassements sont appréciés à part."""
    if ajustement.nature == ajustement.Nature.RECLASSEMENT:
        return ZERO
    return abs(ajustement.incidence_resultat) or ajustement.montant


def anomalies_non_corrigees(mission):
    """Anomalies ouvertes ou dont l'ajustement est seulement proposé, et ajustements que l'entité n'a pas
    comptabilisés, comparés au seuil de signification. Une anomalie reprise par un ajustement n'est comptée qu'une fois."""
    from audit.models import Seuil
    from controles.models import Anomalie

    try:
        seuil = mission.seuil
    except Seuil.DoesNotExist:
        seuil = None
    ajustements = [a for a in mission.ajustements.all() if a.non_corrige]
    reprises = set(mission.ajustements.exclude(anomalie=None).values_list("anomalie_id", flat=True))
    liste = list(mission.anomalies.filter(
        toujours_presente=True, statut__in=[Anomalie.Statut.OUVERTE, Anomalie.Statut.AJUSTEE],
    ).exclude(famille=Anomalie.Famille.LEGAL).exclude(pk__in=reprises))
    insignifiant = seuil.seuil_insignifiant if seuil else ZERO
    total = sum((abs(a.montant) for a in liste if a.montant is not None and abs(a.montant) >= insignifiant), ZERO)
    total += sum((montant_retenu(a) for a in ajustements if montant_retenu(a) >= insignifiant), ZERO)
    return {
        "liste": liste,
        "ajustements": ajustements,
        "nombre": len(liste) + len(ajustements),
        "ouvertes": [a for a in liste if a.statut == Anomalie.Statut.OUVERTE],
        "bloquantes": [a for a in liste if a.statut == Anomalie.Statut.OUVERTE and a.gravite == Anomalie.Gravite.BLOQUANTE],
        "total": total,
        "seuil": seuil,
        "depasse_seuil": bool(seuil and total >= seuil.seuil_signification),
    }


def blocages(rapport, cabinet):
    """Raisons qui empêchent l'export. Une liste vide autorise l'export."""
    if rapport.est_lettre:
        from . import documents

        return documents.blocages(rapport, cabinet)
    m = rapport.mission
    res = []
    if cabinet is None or not cabinet.nom:
        res.append("Renseignez l'identité du cabinet (nom, agrément, inscription) : mentions obligatoires du rapport.")
    if rapport.date_rapport is None:
        res.append("Indiquez la date du rapport (fin effective des travaux).")
    elif m.date_arrete_comptes and rapport.date_rapport < m.date_arrete_comptes:
        res.append("La date du rapport ne peut pas précéder l'arrêté des comptes.")
    if rapport.type == Rapport.Type.GENERAL:
        nc = anomalies_non_corrigees(m)
        if rapport.opinion == OP.SANS_RESERVE:
            if nc["bloquantes"]:
                res.append(f"{len(nc['bloquantes'])} anomalie(s) bloquante(s) encore ouverte(s) : une opinion sans réserve n'est pas possible.")
            if nc["seuil"] and any(a.montant is not None and abs(a.montant) >= nc["seuil"].seuil_signification for a in nc["ouvertes"]):
                res.append("Des anomalies ouvertes dépassent le seuil de signification : justifiez-les ou modifiez l'opinion.")
            if nc["depasse_seuil"]:
                res.append("Le cumul des anomalies non corrigées dépasse le seuil de signification : opinion sans réserve impossible.")
        elif not rapport.fondement_modification.strip():
            res.append("Décrivez le problème qui fonde l'opinion modifiée (NAA 705).")
        if rapport.questions_cles.filter(justifie_reserve=True).exists():
            res.append("Une question clé justifie une réserve : elle doit figurer dans le fondement de l'opinion (NAA 701 § 12 et 15).")
    return res


def avertissements(rapport, langue="fr"):
    if rapport.est_lettre:
        from . import documents

        return documents.avertissements(rapport)
    m = rapport.mission
    res = []
    if rapport.type == Rapport.Type.SPECIAL and m.entite.forme_juridique in SARL:
        res.append("SARL / EURL : le code de commerce ne prévoit pas de régime de conventions réglementées. N'établissez ce "
                   "rapport que si les statuts prévoient une procédure. Les opérations contraires à l'intérêt social relèvent "
                   "de l'abus de biens sociaux (article 800-4° du code de commerce).")
    if rapport.type == Rapport.Type.GENERAL:
        if anomalies_non_corrigees(m)["seuil"] is None:
            res.append("Seuil de signification non fixé (NAA 320).")
        nb = m.feuilles.exclude(statut="terminee").count()
        if nb:
            res.append(f"{nb} feuille(s) de travail ouverte(s) non terminée(s).")
        if m.entite.cotee and not rapport.inclure_questions_cles and rapport.opinion != OP.IMPOSSIBILITE:
            res.append("Entité cotée : la section « Questions clés de l'audit » est obligatoire (NAA 701).")
    if langue != "fr":
        res.append("Les éléments saisis en français (description du problème, questions clés, paragraphes, conventions) sont "
                   "repris tels quels : traduisez-les dans les sections ci-dessous avant l'export.")
    if rapport.date_rapport and m.date_assemblee:
        import datetime as dt

        if rapport.date_rapport > m.date_assemblee - dt.timedelta(days=15):
            res.append("Le rapport est daté moins de 15 jours avant l'assemblée (décret exécutif 11-202, art. 3).")
    return res


# --- Sections -------------------------------------------------------------------------------

@dataclass
class Section:
    code: str
    titre: str
    texte: str
    niveau: int = 2  # 1 = partie, 2 = section
    modifiable: bool = True


def texte_opinion(rapport, chiffres, L=FR):
    m, e, T = rapport.mission, rapport.mission.entite, L.T
    fin = L.date_longue(m.exercice_fin)
    op = rapport.opinion
    debut = T["audit_designe" if op == OP.IMPOSSIBILITE else "audit_effectue"].format(nom=e.raison_sociale)
    debut += T["perimetre"].format(fin=fin) + phrase_chiffres(chiffres, L)
    titre_f = T["titre_fondement"][op]
    motif = T["motif_limitation" if rapport.nature_modification == Rapport.Nature.LIMITATION else "motif_anomalies"]
    avis = T[f"avis_{op}"].format(fin=fin, titre_f=titre_f, motif=motif)
    conclusion = T["conclusion_arrete"].format(certification=T["certification"][op])
    return "\n\n".join([debut, avis, conclusion])


def texte_fondement(rapport, L=FR):
    op, T = rapport.opinion, L.T
    probleme = rapport.fondement_modification.strip()
    if op == OP.IMPOSSIBILITE:
        return probleme or T["probleme_a_decrire"]
    morceaux = [probleme] if op != OP.SANS_RESERVE and probleme else []
    morceaux += [T["normes"], T["independance"], T["suffisance"][op]]
    return "\n\n".join(morceaux)


def texte_paragraphes(rapport, type_, L=FR):
    blocs = []
    for p in rapport.paragraphes.all():
        if p.type != type_:
            continue
        texte = p.texte.strip()
        if p.renvoi_note:
            point = "." if texte.endswith(".") else ""
            texte = texte.rstrip(".") + L.T["renvoi_note"].format(note=p.renvoi_note) + point
        if type_ == ParagrapheComplementaire.Type.OBSERVATION:
            texte += ("" if texte.endswith(".") else ".") + " " + L.T["opinion_non_modifiee"]
        blocs.append((f"{p.titre}\n" if p.titre else "") + texte)
    return "\n\n".join(blocs)


def texte_questions_cles(rapport, L=FR):
    T = L.T
    intro = T["qc_intro"]
    if rapport.opinion_modifiee:
        intro += T["qc_intro_modifiee"].format(titre_f=T["titre_fondement"][rapport.opinion])
    questions = list(rapport.questions_cles.all())
    if not questions:
        return f"{intro}\n\n{T['qc_aucune_autre']}" if rapport.opinion_modifiee else T["qc_aucune"]
    blocs = [intro]
    for q in questions:
        renvoi = T["renvoi_note"].format(note=q.renvoi_note) if q.renvoi_note else ""
        blocs.append(f"{q.titre}{renvoi}\n{T['qc_raison']}{q.raison.strip()}\n{T['qc_reponse']}{q.reponse.strip()}")
    return "\n\n".join(blocs)


def texte_responsabilites_direction(rapport, L=FR):
    m, T = rapport.mission, L.T
    org = organe(m.entite, L)
    arrete = T["arrete_le"].format(organe=org, date=L.date_longue(m.date_arrete_comptes)) if m.date_arrete_comptes \
        else T["arrete"].format(organe=org)
    gerance = T["gerance_sarl"] if m.entite.forme_juridique in SARL else ""
    return T["direction"] + arrete + gerance


def texte_responsabilites_auditeur(rapport, L=FR):
    if rapport.opinion == OP.IMPOSSIBILITE:
        return L.T["auditeur_impossibilite"]
    texte = L.T["auditeur"]
    if rapport.inclure_questions_cles or rapport.mission.entite.cotee:
        texte += L.T["auditeur_qc"]
    return texte


def texte_verifications(rapport, L=FR):
    e = rapport.mission.entite
    dest = L.T["dest_sarl" if e.forme_juridique in SARL else "dest_autres"]
    return L.T["verif"].format(organe=organe(e, L), destinataires=dest)


def texte_irregularites(rapport, L=FR):
    return L.T["irreg"]


def texte_informations_legales(rapport, L=FR):
    a = rapport.mission.anomalies
    phrases = []
    if a.filter(controle="CP_QUART_CAPITAL", toujours_presente=True).exists():
        phrases.append(L.T["info_cp"])
    if a.filter(controle="DELAI_IMPOSSIBLE", toujours_presente=True).exists():
        phrases.append(L.T["info_delai"])
    return "\n\n".join(phrases or [L.T["info_aucune"]])


def sections_general(rapport, chiffres, L=FR):
    op, T = rapport.opinion, L.T
    s = [Section("partie1", T["partie1"], "", 1, False),
         Section("opinion", T["titre_opinion"][op], texte_opinion(rapport, chiffres, L)),
         Section("fondement", T["titre_fondement"][op], texte_fondement(rapport, L))]
    obs = texte_paragraphes(rapport, ParagrapheComplementaire.Type.OBSERVATION, L)
    if obs and op != OP.IMPOSSIBILITE:
        s.append(Section("observations", T["observations"], obs))
    if (rapport.inclure_questions_cles or rapport.mission.entite.cotee) and op != OP.IMPOSSIBILITE:
        s.append(Section("questions_cles", T["questions_cles"], texte_questions_cles(rapport, L)))
    autres = texte_paragraphes(rapport, ParagrapheComplementaire.Type.AUTRE_POINT, L)
    if autres:
        s.append(Section("autres_points", T["autres_points"], autres))
    s += [
        Section("resp_direction", T["resp_direction"], texte_responsabilites_direction(rapport, L)),
        Section("resp_auditeur", T["resp_auditeur"], texte_responsabilites_auditeur(rapport, L)),
        Section("partie2", T["partie2"], "", 1, False),
        Section("verifications", T["verifications"], texte_verifications(rapport, L)),
        Section("irregularites", T["irregularites"], texte_irregularites(rapport, L)),
        Section("informations_legales", T["informations_legales"], texte_informations_legales(rapport, L)),
    ]
    return s


def _convention(c, L=FR):
    T = L.T
    lignes = [T["cv_personne"].format(personne=c.personne_interessee, qualite=c.qualite), T["cv_objet"].format(objet=c.objet.strip())]
    if c.modalites.strip():
        lignes.append(T["cv_modalites"].format(modalites=c.modalites.strip()))
    if c.montant is not None:
        lignes.append(T["cv_montant"].format(montant=L.fmt(c.montant), lettres=L.lettres(c.montant)))
    if c.conclue_exercice:
        if not c.autorisee:
            lignes.append(T["cv_non_autorisee"])
        elif c.date_autorisation:
            lignes.append(T["cv_autorisation"].format(date=L.date_longue(c.date_autorisation)))
        else:
            lignes.append(T["cv_autorisation_oui"])
    return "\n".join(lignes)


def sections_special(rapport, L=FR):
    m, e, T = rapport.mission, rapport.mission.entite, L.T
    article = _carte(L.ARTICLE_CONVENTIONS, e.forme_juridique)
    intro = T["sp_intro"].format(nom=e.raison_sociale, article=article, fin=L.date_longue(m.exercice_fin))
    if e.forme_juridique in SARL:
        intro += T["sp_intro_sarl"]
    intro += T["sp_intro_suite"]
    conventions = list(m.conventions.all())
    nouvelles = [c for c in conventions if c.conclue_exercice and c.autorisee]
    non_autorisees = [c for c in conventions if c.conclue_exercice and not c.autorisee]
    anterieures = [c for c in conventions if not c.conclue_exercice]
    s = [Section("introduction", T["sp_introduction"], intro)]
    if not conventions:
        s.append(Section("conventions", T["sp_conventions"], T["sp_aucune"].format(article=article)))
        return s
    s.append(Section("nouvelles", T["sp_nouvelles"],
                     "\n\n".join(_convention(c, L) for c in nouvelles) if nouvelles else T["sp_aucune_nouvelle"]))
    if non_autorisees:
        s.append(Section("non_autorisees", T["sp_non_autorisees"],
                         T["sp_non_autorisees_intro"] + "\n\n".join(_convention(c, L) for c in non_autorisees)))
    s.append(Section("anterieures", T["sp_anterieures"],
                     "\n\n".join(_convention(c, L) for c in anterieures) if anterieures else T["sp_aucune_anterieure"]))
    return s


def titre_rapport(rapport, L=FR):
    if rapport.est_lettre:
        from . import documents

        return documents.titre(rapport)
    fin = L.date_longue(rapport.mission.exercice_fin)
    if rapport.type == Rapport.Type.GENERAL:
        return L.T["titre_general"], L.T["sous_titre_general"].format(fin=fin)
    return L.T["titre_special"], L.T["sous_titre_special"].format(fin=fin)


def destinataire(rapport, L=FR):
    """En français, le destinataire saisi ; dans les autres langues, la formule d'usage (retouchable comme une section)."""
    if L.CODE == "fr":
        return rapport.destinataire
    return textes_langue(rapport, L.CODE).get("destinataire") or destinataire_par_defaut(rapport.mission.entite, L)


def textes_langue(rapport, code):
    """Textes retouchés pour une langue : {"fr": {...}, "ar": {...}, "en": {...}}."""
    return (rapport.textes or {}).get(code, {})


def sections(rapport, code="fr"):
    """Sections dans l'ordre, avec le texte retouché s'il existe, sinon le texte proposé."""
    if rapport.est_lettre:  # lettres de la mission : français seulement
        from . import documents

        code = "fr"
        liste = documents.sections(rapport)
    elif rapport.type == Rapport.Type.GENERAL:
        liste = sections_general(rapport, chiffres_cles(rapport.mission), get_langue(code))
    else:
        liste = sections_special(rapport, get_langue(code))
    retouches = textes_langue(rapport, code)
    for s in liste:
        retouche = retouches.get(s.code)
        s.propose = s.texte
        if s.modifiable and retouche:
            s.texte = retouche
        s.retouche = bool(s.modifiable and retouche and retouche != s.propose)
    return liste
