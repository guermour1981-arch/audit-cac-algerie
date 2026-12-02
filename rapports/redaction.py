"""Rédaction des rapports du commissaire aux comptes, en français.

Structure du rapport général :
- partie 1 selon les NAA 700, 701, 705 et 706 (décision n° 212 du 18/11/2024 pour 701/705/706) ;
- partie 2 « vérifications et informations spécifiques » selon l'arrêté fixant le contenu des normes
  des rapports du commissaire aux comptes (pris en application du décret exécutif 11-202).

Libellés d'opinion : ceux de la NAA 705, avec en conclusion l'équivalent de l'arrêté
(certification sans réserve, avec réserve, refus de certifier).

Les paragraphes « Responsabilités » suivent la rédaction usuelle des normes internationales dont
les NAA sont la transposition ; ils restent à confronter au texte de la NAA 700.
Chaque texte peut être retouché à l'écran avant l'export.
"""
from dataclasses import dataclass
from decimal import Decimal

from comptabilite.etats import agreger

from .lettres import montant_en_lettres
from .models import ParagrapheComplementaire, Rapport

ZERO = Decimal("0")
OP = Rapport.Opinion


def fmt(montant):
    signe = "-" if montant < 0 else ""
    entier, _, dec = f"{abs(montant):.2f}".partition(".")
    groupes = []
    while entier:
        groupes.insert(0, entier[-3:])
        entier = entier[:-3]
    return f"{signe}{' '.join(groupes)},{dec}"


def date_longue(d):
    mois = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre", "novembre", "décembre"]
    jour = "1er" if d.day == 1 else str(d.day)
    return f"{jour} {mois[d.month - 1]} {d.year}"


# --- Selon la forme juridique ---------------------------------------------------------------

ORGANE_GESTION = {
    "SPA": "le conseil d'administration", "EPE": "le conseil d'administration", "EPIC": "le conseil d'administration",
    "SARL": "le gérant", "EURL": "le gérant", "SNC": "le gérant", "ASSO": "le bureau exécutif",
}
DESTINATAIRE = {
    "SPA": "À l'assemblée générale des actionnaires de {nom}",
    "EPE": "À l'assemblée générale des actionnaires de {nom}",
    "SARL": "À l'assemblée générale des associés de {nom}",
    "SNC": "À l'assemblée générale des associés de {nom}",
    "EURL": "À l'associé unique de {nom}",
    "ASSO": "À l'assemblée générale de l'association {nom}",
    "EPIC": "Au conseil d'administration de {nom}",
}
ARTICLE_CONVENTIONS = {
    "SPA": "l'article 628 du code de commerce",
    "EPE": "l'article 628 du code de commerce",
    # SARL / EURL : le code de commerce (articles 564 à 590 bis 2) n'institue pas de régime de conventions
    # réglementées. Le rapport spécial n'est établi que si les statuts prévoient une procédure.
    "SARL": "les statuts de la société",
    "EURL": "les statuts de la société",
}

# SARL / EURL : obligations de la gérance (article 584) et droit de communication des associés (article 585).
SARL = ("SARL", "EURL")
CERTIFICATION_ARRETE = {
    OP.SANS_RESERVE: "une certification sans réserve",
    OP.AVEC_RESERVE: "une certification avec réserve",
    OP.DEFAVORABLE: "un refus de certifier",
    OP.IMPOSSIBILITE: "un refus de certifier",
}


def organe(entite):
    return ORGANE_GESTION.get(entite.forme_juridique, "l'organe de gestion")


def destinataire_par_defaut(entite):
    return DESTINATAIRE.get(entite.forme_juridique, "À l'assemblée générale de {nom}").format(nom=entite.raison_sociale)


# --- Chiffres clés ----------------------------------------------------------------------------

def chiffres_cles(mission):
    """Total du bilan et résultat net : liasse fiscale si saisie, sinon reconstitution depuis la balance."""
    liasse = {v.poste: v.montant for v in mission.liasse.all() if v.montant is not None}
    balance = list(mission.balance.all())
    a = agreger(balance) if balance else None
    total = liasse.get("TOTAL_ACTIF", a.total_actif if a else None)
    resultat = liasse.get("RESULTAT_NET", a.resultat if a else None)
    return {"total_bilan": total, "resultat": resultat}


def phrase_chiffres(chiffres):
    total, resultat = chiffres["total_bilan"], chiffres["resultat"]
    if total is None or resultat is None:
        return ""
    nature = "bénéficiaire" if resultat >= 0 else "déficitaire"
    return (f" Ces états financiers font ressortir un total du bilan de {fmt(total)} DA ({montant_en_lettres(total)}) "
            f"et un résultat net {nature} de {fmt(abs(resultat))} DA ({montant_en_lettres(abs(resultat))}).")


# --- Aide au choix de l'opinion (NAA 705) -------------------------------------------------------

def proposer_opinion(significatif, nature, diffus):
    if not significatif:
        return OP.SANS_RESERVE
    if nature == Rapport.Nature.LIMITATION:
        return OP.IMPOSSIBILITE if diffus else OP.AVEC_RESERVE
    return OP.DEFAVORABLE if diffus else OP.AVEC_RESERVE


def anomalies_non_corrigees(mission):
    """Anomalies ouvertes ou dont l'ajustement est seulement proposé, comparées au seuil de signification."""
    from audit.models import Seuil
    from controles.models import Anomalie

    try:
        seuil = mission.seuil
    except Seuil.DoesNotExist:
        seuil = None
    liste = list(mission.anomalies.filter(
        toujours_presente=True, statut__in=[Anomalie.Statut.OUVERTE, Anomalie.Statut.AJUSTEE],
    ).exclude(famille=Anomalie.Famille.LEGAL))
    total = sum((abs(a.montant) for a in liste if a.montant is not None
                 and (seuil is None or abs(a.montant) >= seuil.seuil_insignifiant)), ZERO)
    return {
        "liste": liste,
        "ouvertes": [a for a in liste if a.statut == Anomalie.Statut.OUVERTE],
        "bloquantes": [a for a in liste if a.statut == Anomalie.Statut.OUVERTE and a.gravite == Anomalie.Gravite.BLOQUANTE],
        "total": total,
        "seuil": seuil,
        "depasse_seuil": bool(seuil and total >= seuil.seuil_signification),
    }


def blocages(rapport, cabinet):
    """Raisons qui empêchent l'export. Une liste vide autorise l'export."""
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


def avertissements(rapport):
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


def _titre_opinion(op):
    return {
        OP.SANS_RESERVE: "Opinion",
        OP.AVEC_RESERVE: "Opinion avec réserve",
        OP.DEFAVORABLE: "Opinion défavorable",
        OP.IMPOSSIBILITE: "Impossibilité d'exprimer une opinion",
    }[op]


def _titre_fondement(op):
    return {
        OP.SANS_RESERVE: "Fondement de l'opinion",
        OP.AVEC_RESERVE: "Fondement de l'opinion avec réserve",
        OP.DEFAVORABLE: "Fondement de l'opinion défavorable",
        OP.IMPOSSIBILITE: "Fondement de l'impossibilité d'exprimer une opinion",
    }[op]


def texte_opinion(rapport, chiffres):
    m, e = rapport.mission, rapport.mission.entite
    fin = date_longue(m.exercice_fin)
    perimetre = (f"les états financiers de {e.raison_sociale}, qui comprennent le bilan au {fin}, le compte de résultat, "
                 "le tableau des flux de trésorerie et le tableau de variation des capitaux propres pour l'exercice clos à "
                 "cette date, ainsi que l'annexe, comprenant un résumé des principales méthodes comptables.")
    op = rapport.opinion
    if op == OP.IMPOSSIBILITE:
        debut = f"Nous avons été désignés pour effectuer l'audit des {perimetre[4:]}"
    else:
        debut = f"Nous avons effectué l'audit des {perimetre[4:]}"
    debut += phrase_chiffres(chiffres)
    image = (f"une image fidèle de la situation financière de l'entité au {fin}, ainsi que de sa performance financière "
             "et de ses flux de trésorerie pour l'exercice clos à cette date, conformément au système comptable financier (SCF)")
    titre_f = _titre_fondement(op)
    if op == OP.SANS_RESERVE:
        avis = f"À notre avis, les états financiers ci-joints sont réguliers et sincères et donnent, dans tous leurs aspects significatifs, {image}."
    elif op == OP.AVEC_RESERVE:
        motif = "des incidences du problème" if rapport.nature_modification != Rapport.Nature.LIMITATION else "des incidences éventuelles du problème"
        avis = (f"À notre avis, à l'exception {motif} décrit dans la section « {titre_f} » de notre rapport, les états financiers "
                f"ci-joints sont réguliers et sincères et donnent, dans tous leurs aspects significatifs, {image}.")
    elif op == OP.DEFAVORABLE:
        avis = (f"À notre avis, en raison de l'importance du problème décrit dans la section « {titre_f} » de notre rapport, "
                f"les états financiers ci-joints ne sont pas réguliers et sincères et ne donnent pas {image}.")
    else:
        avis = ("Nous n'exprimons pas d'opinion sur les états financiers ci-joints. En raison de l'importance du problème décrit "
                f"dans la section « {titre_f} » de notre rapport, nous n'avons pas pu obtenir les éléments probants suffisants "
                "et appropriés pour fonder une opinion d'audit sur ces états financiers.")
    conclusion = (f"Au sens de l'arrêté fixant le contenu des normes des rapports du commissaire aux comptes, la présente "
                  f"opinion vaut {CERTIFICATION_ARRETE[op]}.")
    return "\n\n".join([debut, avis, conclusion])


def texte_fondement(rapport):
    op = rapport.opinion
    independance = ("Nous sommes indépendants de l'entité conformément aux règles d'éthique et de déontologie applicables à l'audit "
                    "des états financiers en Algérie, notamment la loi n° 10-01 du 29 juin 2010 et le code de déontologie de la "
                    "profession, et nous nous sommes acquittés des autres responsabilités déontologiques qui nous incombent selon ces règles.")
    probleme = rapport.fondement_modification.strip()
    if op == OP.IMPOSSIBILITE:
        return probleme or "[Décrire le problème à l'origine de l'impossibilité d'exprimer une opinion.]"
    normes = ("Nous avons effectué notre audit selon les normes algériennes d'audit (NAA). Les responsabilités qui nous incombent "
              "en vertu de ces normes sont décrites dans la section « Responsabilités de l'auditeur pour l'audit des états "
              "financiers » du présent rapport.")
    suffisance = {
        OP.SANS_RESERVE: "Nous estimons que les éléments probants que nous avons obtenus sont suffisants et appropriés pour fonder notre opinion.",
        OP.AVEC_RESERVE: "Nous estimons que les éléments probants que nous avons obtenus sont suffisants et appropriés pour fonder notre opinion avec réserve.",
        OP.DEFAVORABLE: "Nous estimons que les éléments probants que nous avons obtenus sont suffisants et appropriés pour fonder notre opinion défavorable.",
    }[op]
    morceaux = [probleme] if op != OP.SANS_RESERVE and probleme else []
    morceaux += [normes, independance, suffisance]
    return "\n\n".join(morceaux)


def texte_paragraphes(rapport, type_):
    paragraphes = [p for p in rapport.paragraphes.all() if p.type == type_]
    blocs = []
    for p in paragraphes:
        texte = p.texte.strip()
        if p.renvoi_note:
            fin = "." if texte.endswith(".") else ""
            texte = texte.rstrip(".") + f" (note {p.renvoi_note} de l'annexe)" + fin
        if type_ == ParagrapheComplementaire.Type.OBSERVATION:
            texte += ("" if texte.endswith(".") else ".") + " Notre opinion n'est pas modifiée à l'égard de ce point."
        blocs.append((f"{p.titre}\n" if p.titre else "") + texte)
    return "\n\n".join(blocs)


def texte_questions_cles(rapport):
    intro = ("Les questions clés de l'audit sont les questions qui, selon notre jugement professionnel, ont été les plus importantes "
             "dans l'audit des états financiers de l'exercice. Ces questions ont été traitées dans le contexte de notre audit des "
             "états financiers pris dans leur ensemble et aux fins de la formation de notre opinion sur ceux-ci ; nous n'exprimons "
             "pas une opinion distincte sur ces questions.")
    if rapport.opinion_modifiee:
        intro += (f" Outre le problème décrit dans la section « {_titre_fondement(rapport.opinion)} », nous avons déterminé que les "
                  "questions décrites ci-après constituent les questions clés de l'audit à communiquer dans notre rapport.")
    questions = list(rapport.questions_cles.all())
    if not questions:
        return intro + "\n\nNous avons déterminé qu'il n'y a pas d'autres questions clés de l'audit à communiquer dans notre rapport." \
            if rapport.opinion_modifiee else \
            "Nous avons déterminé qu'il n'y a pas de questions clés de l'audit à communiquer dans notre rapport."
    blocs = [intro]
    for q in questions:
        renvoi = f" (note {q.renvoi_note} de l'annexe)" if q.renvoi_note else ""
        blocs.append(f"{q.titre}{renvoi}\nRaison pour laquelle cette question est considérée comme clé : {q.raison.strip()}\n"
                     f"Réponse apportée dans le cadre de notre audit : {q.reponse.strip()}")
    return "\n\n".join(blocs)


def texte_responsabilites_direction(rapport):
    m = rapport.mission
    org = organe(m.entite)
    arrete = f" Les états financiers ont été arrêtés par {org} le {date_longue(m.date_arrete_comptes)}." if m.date_arrete_comptes \
        else f" Les états financiers ont été arrêtés par {org}."
    gerance = ""
    if m.entite.forme_juridique in SARL:
        gerance = ("\n\nConformément à l'article 584 du code de commerce, le gérant établit l'inventaire, les comptes annuels et "
                   "le rapport de gestion, et les soumet à l'approbation des associés dans un délai de six mois à compter de la "
                   "clôture de l'exercice, accompagnés du rapport du commissaire aux comptes.")
    return ("La direction est responsable de la préparation et de la présentation sincère des états financiers conformément au "
            "système comptable financier, ainsi que du contrôle interne qu'elle considère comme nécessaire pour permettre la "
            "préparation d'états financiers exempts d'anomalies significatives, que celles-ci résultent de fraudes ou d'erreurs."
            "\n\nLors de la préparation des états financiers, c'est à la direction qu'il incombe d'évaluer la capacité de l'entité "
            "à poursuivre son exploitation, de communiquer, le cas échéant, les questions relatives à la continuité de l'exploitation "
            "et d'appliquer le principe comptable de continuité d'exploitation, sauf si elle a l'intention de liquider l'entité ou "
            "de cesser son activité, ou si aucune autre solution réaliste ne s'offre à elle." + arrete + gerance)


def texte_responsabilites_auditeur(rapport):
    if rapport.opinion == OP.IMPOSSIBILITE:
        return ("Notre responsabilité est de conduire un audit des états financiers selon les normes algériennes d'audit et de "
                "délivrer un rapport. Toutefois, en raison du problème décrit dans la section « Fondement de l'impossibilité "
                "d'exprimer une opinion », nous n'avons pas pu obtenir les éléments probants suffisants et appropriés pour fonder "
                "une opinion d'audit sur ces états financiers.\n\nNous sommes indépendants de l'entité conformément aux règles "
                "d'éthique et de déontologie applicables en Algérie, et nous nous sommes acquittés des autres responsabilités "
                "déontologiques qui nous incombent selon ces règles.")
    texte = (
        "Nos objectifs sont d'obtenir l'assurance raisonnable que les états financiers pris dans leur ensemble sont exempts "
        "d'anomalies significatives, que celles-ci résultent de fraudes ou d'erreurs, et de délivrer un rapport contenant notre "
        "opinion. L'assurance raisonnable correspond à un niveau élevé d'assurance, qui ne garantit toutefois pas qu'un audit "
        "réalisé conformément aux NAA permettra toujours de détecter toute anomalie significative existante. Les anomalies peuvent "
        "provenir de fraudes ou résulter d'erreurs et sont considérées comme significatives lorsqu'il est raisonnable de "
        "s'attendre à ce que, individuellement ou collectivement, elles puissent influer sur les décisions économiques que les "
        "utilisateurs des états financiers prennent en se fondant sur ceux-ci."
        "\n\nDans le cadre d'un audit réalisé conformément aux NAA, nous exerçons notre jugement professionnel et faisons preuve "
        "d'esprit critique tout au long de cet audit. En outre :"
        "\n– nous identifions et évaluons les risques que les états financiers comportent des anomalies significatives, que "
        "celles-ci résultent de fraudes ou d'erreurs, concevons et mettons en œuvre des procédures d'audit en réponse à ces "
        "risques, et réunissons des éléments probants suffisants et appropriés pour fonder notre opinion ;"
        "\n– nous acquérons une compréhension du contrôle interne pertinent pour l'audit afin de concevoir des procédures "
        "d'audit appropriées aux circonstances, et non dans le but d'exprimer une opinion sur l'efficacité de celui-ci ;"
        "\n– nous apprécions le caractère approprié des méthodes comptables retenues et le caractère raisonnable des "
        "estimations comptables faites par la direction, de même que des informations y afférentes fournies par cette dernière ;"
        "\n– nous tirons une conclusion quant au caractère approprié de l'utilisation par la direction du principe comptable de "
        "continuité d'exploitation et, selon les éléments probants obtenus, quant à l'existence ou non d'une incertitude "
        "significative liée à des événements ou situations susceptibles de jeter un doute important sur la capacité de l'entité "
        "à poursuivre son exploitation ;"
        "\n– nous évaluons la présentation d'ensemble, la structure et le contenu des états financiers, y compris les "
        "informations fournies dans l'annexe, et apprécions si les états financiers représentent les opérations et événements "
        "sous-jacents d'une manière propre à donner une image fidèle."
        "\n\nNous communiquons aux responsables de la gouvernance notamment l'étendue et le calendrier prévus des travaux d'audit "
        "et nos constatations importantes, y compris toute déficience importante du contrôle interne relevée au cours de notre audit."
    )
    if rapport.inclure_questions_cles or rapport.mission.entite.cotee:
        texte += ("\n\nParmi les questions communiquées aux responsables de la gouvernance, nous déterminons quelles ont été les plus "
                  "importantes dans l'audit des états financiers de l'exercice : ce sont les questions clés de l'audit, que nous "
                  "décrivons dans notre rapport.")
    return texte


def texte_verifications(rapport):
    org = organe(rapport.mission.entite)
    if rapport.mission.entite.forme_juridique in SARL:
        destinataires = "aux associés en application de l'article 585 du code de commerce"
    else:
        destinataires = "aux actionnaires ou associés"
    return ("Nous avons également procédé, conformément aux normes de la profession applicables en Algérie, aux vérifications "
            "spécifiques prévues par la loi.\n\nNous n'avons pas d'observation à formuler sur la sincérité et la concordance avec "
            f"les états financiers des informations données dans le rapport de gestion établi par {org} et dans les documents "
            f"adressés {destinataires} sur la situation financière et les états financiers.")


def texte_irregularites(rapport):
    return ("Nous n'avons pas relevé d'irrégularités ou d'inexactitudes sans incidence sur les états financiers qui appelleraient "
            "une mention de notre part.")


def texte_informations_legales(rapport):
    from controles.models import Anomalie

    phrases = []
    cp = rapport.mission.anomalies.filter(controle="CP_QUART_CAPITAL", toujours_presente=True).first()
    if cp:
        phrases.append("Nous portons à votre connaissance que les capitaux propres de l'entité sont devenus inférieurs au quart du "
                       "capital social. Les dispositions du code de commerce relatives à cette situation trouvent à s'appliquer.")
    if rapport.mission.anomalies.filter(famille=Anomalie.Famille.LEGAL, controle="DELAI_IMPOSSIBLE", toujours_presente=True).exists():
        phrases.append("Nous signalons que le calendrier d'arrêté des comptes et de réunion de l'assemblée n'a pas permis le respect "
                       "des délais légaux de mise à disposition de notre rapport.")
    if not phrases:
        phrases.append("Nous n'avons pas d'autres informations à porter à votre connaissance en application des dispositions "
                       "légales et réglementaires.")
    return "\n\n".join(phrases)


def sections_general(rapport, chiffres):
    op = rapport.opinion
    s = [Section("partie1", "Partie 1 – Rapport sur l'audit des états financiers", "", 1, False),
         Section("opinion", _titre_opinion(op), texte_opinion(rapport, chiffres)),
         Section("fondement", _titre_fondement(op), texte_fondement(rapport))]
    obs = texte_paragraphes(rapport, ParagrapheComplementaire.Type.OBSERVATION)
    if obs and op != OP.IMPOSSIBILITE:
        s.append(Section("observations", "Paragraphe d'observations", obs))
    if (rapport.inclure_questions_cles or rapport.mission.entite.cotee) and op != OP.IMPOSSIBILITE:
        s.append(Section("questions_cles", "Questions clés de l'audit", texte_questions_cles(rapport)))
    autres = texte_paragraphes(rapport, ParagrapheComplementaire.Type.AUTRE_POINT)
    if autres:
        s.append(Section("autres_points", "Autre point", autres))
    s += [
        Section("resp_direction", "Responsabilités de la direction relatives aux états financiers", texte_responsabilites_direction(rapport)),
        Section("resp_auditeur", "Responsabilités de l'auditeur pour l'audit des états financiers", texte_responsabilites_auditeur(rapport)),
        Section("partie2", "Partie 2 – Vérifications et informations spécifiques", "", 1, False),
        Section("verifications", "Vérifications spécifiques", texte_verifications(rapport)),
        Section("irregularites", "Irrégularités et inexactitudes", texte_irregularites(rapport)),
        Section("informations_legales", "Informations prévues par les textes", texte_informations_legales(rapport)),
    ]
    return s


def _convention(c):
    lignes = [f"Personne intéressée : {c.personne_interessee} ({c.qualite}).", f"Nature et objet : {c.objet.strip()}"]
    if c.modalites.strip():
        lignes.append(f"Modalités : {c.modalites.strip()}")
    if c.montant is not None:
        lignes.append(f"Montant pris en compte sur l'exercice : {fmt(c.montant)} DA ({montant_en_lettres(c.montant)}).")
    if c.conclue_exercice:
        if c.autorisee:
            lignes.append(f"Autorisation préalable : {date_longue(c.date_autorisation) if c.date_autorisation else 'oui'}.")
        else:
            lignes.append("Cette convention n'a pas fait l'objet d'une autorisation préalable.")
    return "\n".join(lignes)


def sections_special(rapport):
    m, e = rapport.mission, rapport.mission.entite
    article = ARTICLE_CONVENTIONS.get(e.forme_juridique, "les dispositions légales applicables")
    intro = (f"En notre qualité de commissaire aux comptes de {e.raison_sociale}, nous vous présentons notre rapport sur les "
             f"conventions visées par {article}, pour l'exercice clos le {date_longue(m.exercice_fin)}."
             + (" Le code de commerce ne prévoyant pas de régime de conventions réglementées pour cette forme de société, le présent "
                "rapport est établi en application des clauses statutaires." if e.forme_juridique in SARL else "")
             + "\n\nIl ne nous appartient pas "
             "de rechercher l'existence éventuelle de telles conventions, mais de vous communiquer, sur la base des informations qui "
             "nous ont été données, les caractéristiques et les modalités essentielles de celles dont nous avons été avisés ou que "
             "nous aurions découvertes à l'occasion de notre mission, sans avoir à nous prononcer sur leur utilité et leur "
             "bien-fondé. Il vous appartient d'apprécier l'intérêt qui s'attachait à la conclusion de ces conventions en vue de "
             "leur approbation.")
    conventions = list(m.conventions.all())
    nouvelles = [c for c in conventions if c.conclue_exercice and c.autorisee]
    non_autorisees = [c for c in conventions if c.conclue_exercice and not c.autorisee]
    anterieures = [c for c in conventions if not c.conclue_exercice]
    s = [Section("introduction", "Objet du rapport", intro)]
    if not conventions:
        s.append(Section("conventions", "Conventions", "Nous vous informons qu'il ne nous a été donné avis d'aucune convention "
                         f"visée par {article}, conclue au cours de l'exercice ou dont l'exécution se serait poursuivie au cours de "
                         "l'exercice, et que nous n'en avons pas découvert à l'occasion de notre mission."))
        return s
    s.append(Section("nouvelles", "Conventions conclues et autorisées au cours de l'exercice",
                     "\n\n".join(_convention(c) for c in nouvelles) if nouvelles else
                     "Il ne nous a été donné avis d'aucune convention autorisée au cours de l'exercice."))
    if non_autorisees:
        s.append(Section("non_autorisees", "Conventions conclues sans autorisation préalable",
                         "Nous vous signalons les conventions suivantes, qui n'ont pas fait l'objet de la procédure d'autorisation "
                         "préalable :\n\n" + "\n\n".join(_convention(c) for c in non_autorisees)))
    s.append(Section("anterieures", "Conventions conclues au cours d'exercices antérieurs et dont l'exécution s'est poursuivie",
                     "\n\n".join(_convention(c) for c in anterieures) if anterieures else
                     "Il ne nous a été donné avis d'aucune convention antérieure dont l'exécution se serait poursuivie au cours de l'exercice."))
    return s


def titre_rapport(rapport):
    fin = date_longue(rapport.mission.exercice_fin)
    if rapport.type == Rapport.Type.GENERAL:
        return ("Rapport général du commissaire aux comptes", f"Rapport de l'auditeur indépendant sur les états financiers de l'exercice clos le {fin}")
    return ("Rapport spécial du commissaire aux comptes", f"Conventions réglementées – exercice clos le {fin}")


def sections(rapport):
    """Sections dans l'ordre, avec le texte retouché s'il existe, sinon le texte proposé."""
    if rapport.type == Rapport.Type.GENERAL:
        liste = sections_general(rapport, chiffres_cles(rapport.mission))
    else:
        liste = sections_special(rapport)
    for s in liste:
        retouche = (rapport.textes or {}).get(s.code)
        s.propose = s.texte
        if s.modifiable and retouche:
            s.texte = retouche
        s.retouche = bool(s.modifiable and retouche and retouche != s.propose)
    return liste
