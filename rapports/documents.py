"""Documents de chaque mission, en français : lettre de mission (C04, NAA 210), lettre d'affirmation de la
direction (C14, NAA 580) et lettre à la gouvernance (C17 ; NAA 701 § 17, NAA 705 et NAA 706).

Comme pour les rapports, chaque section est proposée à partir des données de la mission et reste retouchable
à l'écran avant l'export. Les mentions entre crochets sont à compléter.
"""
from decimal import Decimal

from .langues import langue as get_langue
from .models import ParagrapheComplementaire, Rapport

FR = get_langue("fr")
ZERO = Decimal("0")
SARL = ("SARL", "EURL")

# Interlocuteur de la direction, pour l'en-tête de la lettre de mission.
DIRIGEANT = {
    "SPA": "Au président-directeur général de {nom}", "EPE": "Au président-directeur général de {nom}",
    "EPIC": "Au directeur général de {nom}", "SARL": "Au gérant de {nom}", "EURL": "Au gérant de {nom}",
    "SNC": "Au gérant de {nom}", "ASSO": "Au président de l'association {nom}", "": "Au dirigeant de {nom}",
}
# Personnes constituant le gouvernement d'entreprise, destinataires de la lettre à la gouvernance.
GOUVERNANCE = {
    "SPA": "Au conseil d'administration de {nom}", "EPE": "Au conseil d'administration de {nom}",
    "EPIC": "Au conseil d'administration de {nom}", "SARL": "Au gérant de {nom}", "EURL": "Au gérant de {nom}",
    "SNC": "Au gérant de {nom}", "ASSO": "Au bureau exécutif de l'association {nom}", "": "À l'organe de gestion de {nom}",
}
SIGNATAIRES = {
    "SPA": "Le président-directeur général", "EPE": "Le président-directeur général", "EPIC": "Le directeur général",
    "SARL": "Le gérant", "EURL": "Le gérant", "SNC": "Le gérant", "ASSO": "Le président", "": "Le dirigeant",
}

TITRES = {
    Rapport.Type.MISSION: ("Lettre de mission", "Audit légal des états financiers – {periode}"),
    Rapport.Type.AFFIRMATION: ("Lettre d'affirmation", "Déclarations écrites de la direction (NAA 580) – exercice clos le {fin}"),
    Rapport.Type.GOUVERNANCE: ("Communication aux personnes constituant le gouvernement d'entreprise",
                               "Audit des états financiers de l'exercice clos le {fin} – confidentiel"),
}
REFERENCES = {Rapport.Type.MISSION: "C04", Rapport.Type.AFFIRMATION: "C14", Rapport.Type.GOUVERNANCE: "C17"}


def _carte(table, forme):
    return table.get(forme, table[""])


def destinataire_par_defaut(type_, entite, cabinet=None):
    if type_ == Rapport.Type.MISSION:
        return _carte(DIRIGEANT, entite.forme_juridique).format(nom=entite.raison_sociale)
    if type_ == Rapport.Type.GOUVERNANCE:
        return _carte(GOUVERNANCE, entite.forme_juridique).format(nom=entite.raison_sociale)
    nom = cabinet.nom if cabinet and cabinet.nom else "[nom du commissaire aux comptes]"
    return f"Au commissaire aux comptes, {nom}"


def signataires_par_defaut(type_, entite):
    lignes = [_carte(SIGNATAIRES, entite.forme_juridique)]
    if type_ == Rapport.Type.AFFIRMATION:
        lignes.append("Le responsable des finances et de la comptabilité")
    return "\n".join(lignes)


def signataires(rapport):
    texte = rapport.signataires_entite.strip() or signataires_par_defaut(rapport.type, rapport.mission.entite)
    return [x.strip() for x in texte.splitlines() if x.strip()]


def titre(rapport):
    m = rapport.mission
    principal, sous = TITRES[rapport.type]
    if m.mandat_debut and m.mandat_fin and m.mandat_fin > m.mandat_debut:
        periode = f"exercices {m.mandat_debut} à {m.mandat_fin}"
    else:
        periode = f"exercice clos le {FR.date_longue(m.exercice_fin)}"
    return principal, sous.format(fin=FR.date_longue(m.exercice_fin), periode=periode)


def _date(d, defaut="[date]"):
    return FR.date_longue(d) if d else defaut


def _montant(x):
    return f"{FR.fmt(x)} DA"


def _ajustement(n, a):
    ligne = f"{n}. {a.libelle} : débit {a.compte_debit}, crédit {a.compte_credit}, {_montant(a.montant)}"
    if a.nature == a.Nature.RECLASSEMENT:
        return ligne + " (reclassement, sans incidence sur le résultat)."
    return ligne + f" ; incidence sur le résultat avant impôt : {_montant(a.incidence_resultat)}."


def _anomalie(n, a):
    montant = f", {_montant(a.montant)}" if a.montant is not None else ""
    return f"{n}. {a.titre}{montant}."


def liste_non_corrigees(mission):
    """Lignes des anomalies non corrigées, ajustements d'abord, puis anomalies non reprises dans un ajustement."""
    from .redaction import anomalies_non_corrigees

    nc = anomalies_non_corrigees(mission)
    lignes = [_ajustement(i, a) for i, a in enumerate(nc["ajustements"], 1)]
    debut = len(lignes)
    # Seules les anomalies chiffrées sont des anomalies dans les comptes ; les alertes de procédure (seuil non fixé)
    # et les variations de revue analytique restent dans la synthèse mais pas dans les lettres.
    chiffrees = [a for a in nc["liste"] if a.montant is not None and a.famille != a.Famille.ANALYTIQUE]
    lignes += [_anomalie(debut + i, a) for i, a in enumerate(chiffrees, 1)]
    return lignes, nc


# --- Lettre de mission (NAA 210) ----------------------------------------------------------------

def sections_mission(rapport):
    from .redaction import Section, organe

    m, e = rapport.mission, rapport.mission.entite
    fin = FR.date_longue(m.exercice_fin)
    designation = f"par décision du {_date(m.date_designation)}" if m.date_designation else "par l'organe compétent"
    if m.mandat_debut and m.mandat_fin:
        duree = f" pour les exercices {m.mandat_debut} à {m.mandat_fin}"
    else:
        duree = ""
    objet = (
        f"Nous avons été désignés commissaire aux comptes de {e.raison_sociale} {designation}{duree}. Conformément aux "
        "articles 7 et 8 du code de déontologie du commissaire aux comptes et à la norme algérienne d'audit NAA 210, la "
        "présente lettre a pour objet de confirmer notre compréhension commune des termes de notre mission, de ses objectifs "
        "et des responsabilités de chacun."
    )
    objectif = (
        f"Notre mission porte sur l'audit des états financiers de {e.raison_sociale} établis conformément au système "
        "comptable financier (SCF) : bilan, compte de résultat, tableau des flux de trésorerie, tableau de variation des "
        f"capitaux propres et annexe, pour l'exercice clos le {fin} et les exercices suivants de notre mandat.\n\n"
        "L'objectif de notre audit est d'obtenir l'assurance raisonnable que les états financiers pris dans leur ensemble "
        "sont exempts d'anomalies significatives, que celles-ci proviennent de fraudes ou résultent d'erreurs, et d'émettre "
        "un rapport contenant notre opinion sur leur régularité, leur sincérité et l'image fidèle qu'ils donnent."
    )
    auditeur = (
        "Nous conduirons notre audit selon les normes algériennes d'audit (NAA). Ces normes requièrent que nous respections "
        "les règles d'éthique et que nous planifiions et réalisions l'audit de façon à obtenir l'assurance raisonnable "
        "décrite ci-dessus. Un audit implique la mise en œuvre de procédures en vue de recueillir des éléments probants "
        "concernant les montants et les informations fournis dans les états financiers. Le choix des procédures relève de "
        "notre jugement professionnel, y compris l'évaluation des risques d'anomalies significatives.\n\n"
        "En raison des limites inhérentes à un audit et au contrôle interne, il existe un risque inévitable que certaines "
        "anomalies significatives ne soient pas détectées, même si l'audit est correctement planifié et réalisé selon les "
        "NAA. Notre audit ne constitue pas un examen destiné à exprimer une opinion sur l'efficacité du contrôle interne ; "
        "nous vous communiquerons toutefois par écrit les faiblesses significatives que nous aurions relevées."
    )
    direction = (
        f"Notre audit sera réalisé en partant du principe que {organe(e)} et la direction reconnaissent et comprennent "
        "qu'ils ont la responsabilité :\n"
        "a) de l'établissement et de la présentation sincère des états financiers conformément au système comptable "
        "financier ;\n"
        "b) du contrôle interne qu'ils estiment nécessaire pour permettre l'établissement d'états financiers exempts "
        "d'anomalies significatives, que celles-ci proviennent de fraudes ou résultent d'erreurs ;\n"
        "c) de nous donner accès à toutes les informations dont ils ont connaissance et qui sont pertinentes pour "
        "l'établissement des états financiers (documents comptables, pièces justificatives, procès-verbaux des organes "
        "sociaux), aux informations complémentaires que nous pourrions demander, et aux personnes au sein de l'entité "
        "auprès desquelles nous estimerions nécessaire de recueillir des éléments probants.\n\n"
        "Nous demanderons à la direction, à la fin de nos travaux, une confirmation écrite des déclarations faites dans "
        "le cadre de l'audit (lettre d'affirmation, NAA 580)."
    )
    if e.forme_juridique in SARL:
        conventions = ("le cas échéant, un rapport spécial sur les conventions, si les statuts de la société prévoient une "
                       "procédure d'autorisation ;")
    elif e.forme_juridique in ("SPA", "EPE"):
        conventions = "un rapport spécial sur les conventions réglementées (article 628 du code de commerce) ;"
    else:
        conventions = "les rapports spéciaux prévus par les textes applicables à l'entité ;"
    rapports = (
        "À l'issue de chaque exercice, nous émettrons :\n"
        "a) un rapport général contenant notre opinion sur les états financiers, établi selon les NAA 700, 701, 705 et 706 "
        "et l'arrêté du ministre des finances fixant le contenu des normes des rapports du commissaire aux comptes ;\n"
        f"b) {conventions}\n"
        "c) les autres rapports prévus par cet arrêté lorsque les circonstances l'exigent.\n\n"
        "La forme et le contenu de notre rapport général pourront devoir être modifiés en fonction des constatations de "
        "notre audit. Nos rapports seront déposés au moins quinze jours avant la réunion de l'assemblée appelée à statuer "
        "sur les comptes (décret exécutif n° 11-202), ce qui suppose que les états financiers arrêtés nous soient remis "
        "en temps utile."
    )
    jalons = []
    if m.date_arrete_comptes:
        jalons.append(f"arrêté des comptes prévu le {_date(m.date_arrete_comptes)}")
    if m.date_reception_comptes:
        jalons.append(f"remise des états financiers arrêtés au plus tard le {_date(m.date_reception_comptes)}")
    if m.date_assemblee:
        jalons.append(f"assemblée prévue le {_date(m.date_assemblee)}")
    calendrier = (
        "Nos travaux se dérouleront en une intervention intermédiaire (prise de connaissance, évaluation du contrôle "
        "interne) et une intervention finale après la remise des états financiers arrêtés. "
        + ("Calendrier retenu : " + " ; ".join(jalons) + "." if jalons else "[Préciser le calendrier des interventions.]")
        + "\n\nÉquipe : [nom du commissaire aux comptes signataire et des collaborateurs]."
    )
    if rapport.honoraires:
        montant = f"{_montant(rapport.honoraires)} hors taxes ({FR.lettres(rapport.honoraires)})"
    else:
        montant = "[montant] DA hors taxes"
    honoraires = (
        f"Nos honoraires sont fixés à {montant} par exercice, conformément à la réglementation en vigueur. Ils sont "
        "facturés [modalités de facturation]. Les frais de déplacement et de mission éventuels sont facturés en sus, "
        "sur justificatifs."
    )
    acceptation = (
        "Nous vous serions obligés de bien vouloir nous retourner un exemplaire de la présente lettre, revêtu de la mention "
        "« Lu et approuvé, bon pour accord », daté et signé, pour marquer votre accord sur les termes de notre mission. "
        "Cette lettre reste valable pour les exercices suivants de notre mandat, sauf modification des circonstances."
    )
    return [
        Section("objet", "Objet de la mission", objet),
        Section("objectif", "Objectif et étendue de l'audit", objectif),
        Section("auditeur", "Responsabilités du commissaire aux comptes", auditeur),
        Section("direction", "Responsabilités de la direction", direction),
        Section("rapports", "Rapports attendus et délais", rapports),
        Section("calendrier", "Calendrier et équipe", calendrier),
        Section("honoraires", "Honoraires", honoraires),
        Section("acceptation", "Acceptation", acceptation),
    ]


# --- Lettre d'affirmation (NAA 580) ------------------------------------------------------------

def sections_affirmation(rapport):
    from .redaction import Section

    m, e = rapport.mission, rapport.mission.entite
    fin = FR.date_longue(m.exercice_fin)
    lettre_mission = Rapport.objects.filter(mission=m, type=Rapport.Type.MISSION).exclude(date_rapport=None).first()
    ref_lettre = f" du {_date(lettre_mission.date_rapport)}" if lettre_mission else ""
    intro = (
        f"La présente lettre vous est adressée dans le cadre de votre audit des états financiers de {e.raison_sociale} "
        f"pour l'exercice clos le {fin}, en vue d'exprimer une opinion sur le fait que ces états financiers sont réguliers "
        "et sincères et donnent, dans tous leurs aspects significatifs, une image fidèle conformément au système comptable "
        "financier (SCF).\n\n"
        "Nous confirmons, au mieux de notre connaissance et de notre jugement, et après avoir procédé aux demandes "
        "d'informations que nous avons jugées nécessaires, les déclarations suivantes."
    )
    etats = (
        f"a) Nous avons rempli nos responsabilités, telles que définies dans votre lettre de mission{ref_lettre}, pour "
        "l'établissement des états financiers conformément au SCF ; en particulier, ils sont réguliers et sincères et "
        "donnent une image fidèle.\n"
        "b) Les hypothèses importantes retenues pour les estimations comptables, y compris celles évaluées à la juste "
        "valeur, sont raisonnables.\n"
        "c) Les relations et transactions avec les parties liées ont été correctement comptabilisées et présentées dans "
        "l'annexe.\n"
        "d) Tous les événements survenus après la date de clôture qui exigent un ajustement ou une information dans "
        "l'annexe ont été ajustés ou mentionnés.\n"
        "e) Les incidences des anomalies non corrigées, listées ci-après, ne sont significatives ni individuellement ni "
        "en cumulé pour les états financiers pris dans leur ensemble."
    )
    informations = (
        "a) Nous vous avons donné accès à toutes les informations dont nous avons connaissance et qui sont pertinentes "
        "pour l'établissement des états financiers : documents comptables, pièces justificatives, procès-verbaux des "
        "réunions des organes sociaux et autres éléments.\n"
        "b) Nous vous avons fourni les informations complémentaires demandées pour les besoins de l'audit et un accès "
        "sans restriction aux personnes de l'entité auprès desquelles vous avez jugé nécessaire de recueillir des "
        "éléments probants.\n"
        "c) Toutes les opérations ont été enregistrées dans la comptabilité et sont reflétées dans les états financiers."
    )
    fraude = (
        "a) Nous reconnaissons notre responsabilité dans la conception, la mise en place et le maintien du contrôle interne "
        "destiné à prévenir et détecter la fraude.\n"
        "b) Nous vous avons communiqué les résultats de notre évaluation du risque que les états financiers puissent "
        "comporter des anomalies significatives résultant de fraudes.\n"
        "c) Nous n'avons connaissance d'aucune fraude ni suspicion de fraude impliquant la direction, des salariés ayant "
        "un rôle clé dans le contrôle interne ou d'autres personnes, dès lors qu'elle pourrait avoir une incidence "
        "significative sur les états financiers, ni d'aucune allégation de fraude communiquée par des salariés, "
        "d'anciens salariés, des autorités ou d'autres tiers, sauf : [néant ou description]."
    )
    conformite = (
        "a) Nous vous avons communiqué tous les cas connus de non-respect ou de suspicion de non-respect des textes "
        "législatifs et réglementaires dont les effets devraient être pris en compte lors de l'établissement des états "
        "financiers.\n"
        "b) Nous vous avons communiqué tous les litiges et réclamations, réels ou potentiels, dont les effets devraient "
        "être pris en compte ; ils ont été comptabilisés ou mentionnés dans l'annexe conformément au SCF.\n"
        "c) Nous vous avons communiqué l'identité des parties liées et toutes les relations et transactions avec elles "
        "dont nous avons connaissance."
    )
    continuite = (
        "Nous n'avons connaissance d'aucun événement ni d'aucune circonstance susceptible de mettre en cause la "
        "continuité de l'exploitation dans les douze mois suivant la clôture, autre que ceux mentionnés dans l'annexe : "
        "[néant ou description]."
    )
    lignes, _ = liste_non_corrigees(m)
    if lignes:
        non_corrigees = ("Anomalies relevées au cours de votre audit et non corrigées dans les états financiers :\n"
                         + "\n".join(lignes)
                         + "\n\nNous estimons que leurs incidences ne sont significatives ni individuellement ni en cumulé, "
                           "pour les raisons suivantes : [motifs].")
    else:
        non_corrigees = "Aucune anomalie relevée au cours de votre audit n'est restée non corrigée dans les états financiers."
    return [
        Section("introduction", "Objet", intro),
        Section("etats", "États financiers", etats),
        Section("informations", "Informations fournies", informations),
        Section("fraude", "Fraude", fraude),
        Section("conformite", "Textes législatifs et réglementaires, litiges et parties liées", conformite),
        Section("continuite", "Continuité d'exploitation", continuite),
        Section("non_corrigees", "Anomalies non corrigées", non_corrigees),
    ]


# --- Lettre à la gouvernance -------------------------------------------------------------------

def sections_gouvernance(rapport):
    from .redaction import Section

    m, e = rapport.mission, rapport.mission.entite
    fin = FR.date_longue(m.exercice_fin)
    general = Rapport.objects.filter(mission=m, type=Rapport.Type.GENERAL).first()
    intro = (
        f"Au terme de nos travaux d'audit des états financiers de {e.raison_sociale} pour l'exercice clos le {fin}, et "
        "avant l'émission de nos rapports, nous vous communiquons les points importants relevés. Cette communication "
        "vous est destinée ; elle n'a pas vocation à être diffusée à des tiers."
    )
    s = [Section("introduction", "Objet", intro)]

    op = general.opinion if general else Rapport.Opinion.SANS_RESERVE
    if general and general.opinion_modifiee:
        probleme = general.fondement_modification.strip() or "[description du problème]"
        texte = (f"Nous envisageons d'exprimer une {general.get_opinion_display().lower()} (NAA 705). Le problème à "
                 f"l'origine de cette modification est le suivant :\n{probleme}\n\nLa formulation envisagée figure dans le "
                 "projet de rapport joint.")
    else:
        texte = ("En l'état de nos travaux, et sous réserve de leur achèvement, nous envisageons d'exprimer une opinion sans "
                 "réserve sur les états financiers.")
    if general:
        obs = [p for p in general.paragraphes.all() if p.type == ParagrapheComplementaire.Type.OBSERVATION]
        if obs and op != Rapport.Opinion.IMPOSSIBILITE:
            texte += ("\n\nNous prévoyons d'inclure dans notre rapport un paragraphe d'observations (NAA 706) sur : "
                      + " ; ".join(p.titre or p.texte[:80] for p in obs) + ".")
        qc = list(general.questions_cles.all())
        if qc and (general.inclure_questions_cles or e.cotee):
            texte += ("\n\nQuestions clés de l'audit que nous prévoyons de décrire dans notre rapport (NAA 701) : "
                      + " ; ".join(q.titre for q in qc) + ".")
    s.append(Section("opinion", "Opinion envisagée", texte))

    comptabilises = [a for a in m.ajustements.all() if not a.non_corrige]
    if comptabilises:
        effet = sum((a.incidence_resultat for a in comptabilises), ZERO)
        texte = (f"À la suite de nos travaux, {len(comptabilises)} ajustement(s) ont été comptabilisés par l'entité, pour une "
                 f"incidence totale de {_montant(effet)} sur le résultat avant impôt.")
    else:
        texte = "Aucun ajustement n'a été comptabilisé par l'entité à la suite de nos travaux."
    s.append(Section("ajustements", "Ajustements comptabilisés", texte))

    lignes, nc = liste_non_corrigees(m)
    if lignes:
        texte = ("Les anomalies suivantes, relevées au cours de nos travaux, n'ont pas été corrigées :\n" + "\n".join(lignes)
                 + f"\n\nLeur cumul retenu s'élève à {_montant(nc['total'])}")
        if nc["seuil"]:
            texte += f", pour un seuil de signification de {_montant(nc['seuil'].seuil_signification)}"
        texte += (". Nous vous demandons de les corriger. À défaut, nous apprécierons leur incidence sur notre opinion "
                  "et la direction devra en justifier le maintien dans sa lettre d'affirmation (NAA 580).")
    else:
        texte = "Aucune anomalie relevée au cours de nos travaux ne reste non corrigée."
    s.append(Section("non_corrigees", "Anomalies non corrigées", texte))

    s += [
        Section("controle_interne", "Faiblesses du contrôle interne",
                "Au cours de nos travaux, nous avons relevé les faiblesses suivantes du contrôle interne, que nous jugeons "
                "suffisamment importantes pour être portées à votre attention : [description, incidence possible et "
                "recommandation, ou mention qu'aucune faiblesse significative n'a été relevée]."),
        Section("autres", "Autres points",
                "[Difficultés importantes rencontrées pendant l'audit, désaccords avec la direction, déclarations écrites "
                "demandées, ou mention « néant ».]"),
        Section("independance", "Indépendance",
                "Nous vous confirmons que nous avons respecté les règles d'indépendance et d'incompatibilité prévues par la "
                "loi n° 10-01 et le code de déontologie du commissaire aux comptes pendant toute la durée de nos travaux."),
        Section("conclusion", "Conclusion",
                "Nous restons à votre disposition pour vous présenter ces points et en discuter avant l'arrêté définitif de "
                "nos rapports."),
    ]
    return s


def sections(rapport):
    if rapport.type == Rapport.Type.MISSION:
        return sections_mission(rapport)
    if rapport.type == Rapport.Type.AFFIRMATION:
        return sections_affirmation(rapport)
    return sections_gouvernance(rapport)


def blocages(rapport, cabinet):
    res = []
    if cabinet is None or not cabinet.nom:
        res.append("Renseignez l'identité du cabinet (nom, agrément, inscription).")
    if rapport.date_rapport is None:
        res.append("Indiquez la date de la lettre.")
    m = rapport.mission
    if rapport.type == Rapport.Type.AFFIRMATION and rapport.date_rapport and m.date_arrete_comptes \
            and rapport.date_rapport < m.date_arrete_comptes:
        res.append("La lettre d'affirmation ne peut pas précéder l'arrêté des comptes.")
    return res


def avertissements(rapport):
    m = rapport.mission
    res = []
    if rapport.type == Rapport.Type.MISSION and not rapport.honoraires:
        res.append("Honoraires non renseignés : la lettre portera « [montant] ».")
    if rapport.type == Rapport.Type.AFFIRMATION:
        general = Rapport.objects.filter(mission=m, type=Rapport.Type.GENERAL).first()
        if general and general.date_rapport and rapport.date_rapport and rapport.date_rapport > general.date_rapport:
            res.append("NAA 580 : la lettre d'affirmation doit être datée au plus près du rapport général, et jamais après.")
        _, nc = liste_non_corrigees(m)
        if nc["depasse_seuil"]:
            res.append("Le cumul des anomalies non corrigées atteint le seuil de signification : la direction ne peut pas "
                       "affirmer que leur incidence n'est pas significative.")
    from .redaction import sections as sections_retouchees

    if any("[" in s.texte for s in sections_retouchees(rapport, "fr")):
        res.append("Des mentions entre crochets restent à compléter avant l'envoi.")
    return res
