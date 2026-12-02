from ..lettres import montant_en_lettres_langue

CODE = "fr"
RTL = False
MOIS = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre", "novembre", "décembre"]


def date_longue(d):
    jour = "1er" if d.day == 1 else str(d.day)
    return f"{jour} {MOIS[d.month - 1]} {d.year}"


def fmt(montant):
    signe = "-" if montant < 0 else ""
    entier, _, dec = f"{abs(montant):.2f}".partition(".")
    groupes = []
    while entier:
        groupes.insert(0, entier[-3:])
        entier = entier[:-3]
    return f"{signe}{' '.join(groupes)},{dec}"


def lettres(montant):
    return montant_en_lettres_langue(montant, "fr")


ORGANE = {
    "SPA": "le conseil d'administration", "EPE": "le conseil d'administration", "EPIC": "le conseil d'administration",
    "SARL": "le gérant", "EURL": "le gérant", "SNC": "le gérant", "ASSO": "le bureau exécutif",
    "": "l'organe de gestion",
}
DESTINATAIRE = {
    "SPA": "À l'assemblée générale des actionnaires de {nom}",
    "EPE": "À l'assemblée générale des actionnaires de {nom}",
    "SARL": "À l'assemblée générale des associés de {nom}",
    "SNC": "À l'assemblée générale des associés de {nom}",
    "EURL": "À l'associé unique de {nom}",
    "ASSO": "À l'assemblée générale de l'association {nom}",
    "EPIC": "Au conseil d'administration de {nom}",
    "": "À l'assemblée générale de {nom}",
}
ARTICLE_CONVENTIONS = {
    "SPA": "l'article 628 du code de commerce",
    "EPE": "l'article 628 du code de commerce",
    "SARL": "les statuts de la société",
    "EURL": "les statuts de la société",
    "": "les dispositions légales applicables",
}
FORMES = {
    "SPA": "Société par actions (SPA)", "SARL": "Société à responsabilité limitée (SARL)",
    "EURL": "Entreprise unipersonnelle à responsabilité limitée (EURL)", "SNC": "Société en nom collectif (SNC)",
    "EPE": "Entreprise publique économique (EPE)",
    "EPIC": "Établissement public à caractère industriel et commercial (EPIC)", "ASSO": "Association", "AUTRE": "",
}

T = {
    # Titres
    "titre_general": "Rapport général du commissaire aux comptes",
    "sous_titre_general": "Rapport de l'auditeur indépendant sur les états financiers de l'exercice clos le {fin}",
    "titre_special": "Rapport spécial du commissaire aux comptes",
    "sous_titre_special": "Conventions réglementées – exercice clos le {fin}",
    "partie1": "Partie 1 – Rapport sur l'audit des états financiers",
    "partie2": "Partie 2 – Vérifications et informations spécifiques",
    "titre_opinion": {"sans_reserve": "Opinion", "avec_reserve": "Opinion avec réserve",
                      "defavorable": "Opinion défavorable", "impossibilite": "Impossibilité d'exprimer une opinion"},
    "titre_fondement": {"sans_reserve": "Fondement de l'opinion", "avec_reserve": "Fondement de l'opinion avec réserve",
                        "defavorable": "Fondement de l'opinion défavorable",
                        "impossibilite": "Fondement de l'impossibilité d'exprimer une opinion"},
    "observations": "Paragraphe d'observations",
    "questions_cles": "Questions clés de l'audit",
    "autres_points": "Autre point",
    "resp_direction": "Responsabilités de la direction relatives aux états financiers",
    "resp_auditeur": "Responsabilités de l'auditeur pour l'audit des états financiers",
    "verifications": "Vérifications spécifiques",
    "irregularites": "Irrégularités et inexactitudes",
    "informations_legales": "Informations prévues par les textes",
    # Opinion
    "audit_effectue": "Nous avons effectué l'audit des états financiers de {nom}",
    "audit_designe": "Nous avons été désignés pour effectuer l'audit des états financiers de {nom}",
    "perimetre": (", qui comprennent le bilan au {fin}, le compte de résultat, le tableau des flux de trésorerie et le tableau de "
                  "variation des capitaux propres pour l'exercice clos à cette date, ainsi que l'annexe, comprenant un résumé des "
                  "principales méthodes comptables."),
    "chiffres": (" Ces états financiers font ressortir un total du bilan de {total} DA ({total_l}) et un résultat net {nature} "
                 "de {res} DA ({res_l})."),
    "beneficiaire": "bénéficiaire", "deficitaire": "déficitaire",
    "avis_sans_reserve": ("À notre avis, les états financiers ci-joints sont réguliers et sincères et donnent, dans tous leurs aspects "
                          "significatifs, une image fidèle de la situation financière de l'entité au {fin}, ainsi que de sa performance "
                          "financière et de ses flux de trésorerie pour l'exercice clos à cette date, conformément au système comptable "
                          "financier (SCF)."),
    "avis_avec_reserve": ("À notre avis, à l'exception {motif} décrit dans la section « {titre_f} » de notre rapport, les états financiers "
                          "ci-joints sont réguliers et sincères et donnent, dans tous leurs aspects significatifs, une image fidèle de la "
                          "situation financière de l'entité au {fin}, ainsi que de sa performance financière et de ses flux de trésorerie "
                          "pour l'exercice clos à cette date, conformément au système comptable financier (SCF)."),
    "motif_anomalies": "des incidences du problème", "motif_limitation": "des incidences éventuelles du problème",
    "avis_defavorable": ("À notre avis, en raison de l'importance du problème décrit dans la section « {titre_f} » de notre rapport, "
                         "les états financiers ci-joints ne sont pas réguliers et sincères et ne donnent pas une image fidèle de la "
                         "situation financière de l'entité au {fin}, ainsi que de sa performance financière et de ses flux de trésorerie "
                         "pour l'exercice clos à cette date, conformément au système comptable financier (SCF)."),
    "avis_impossibilite": ("Nous n'exprimons pas d'opinion sur les états financiers ci-joints. En raison de l'importance du problème "
                           "décrit dans la section « {titre_f} » de notre rapport, nous n'avons pas pu obtenir les éléments probants "
                           "suffisants et appropriés pour fonder une opinion d'audit sur ces états financiers."),
    "conclusion_arrete": ("Au sens de l'arrêté fixant le contenu des normes des rapports du commissaire aux comptes, la présente opinion "
                          "vaut {certification}."),
    "certification": {"sans_reserve": "une certification sans réserve", "avec_reserve": "une certification avec réserve",
                      "defavorable": "un refus de certifier", "impossibilite": "un refus de certifier"},
    # Fondement
    "normes": ("Nous avons effectué notre audit selon les normes algériennes d'audit (NAA). Les responsabilités qui nous incombent "
               "en vertu de ces normes sont décrites dans la section « Responsabilités de l'auditeur pour l'audit des états "
               "financiers » du présent rapport."),
    "independance": ("Nous sommes indépendants de l'entité conformément aux règles d'éthique et de déontologie applicables à l'audit "
                     "des états financiers en Algérie, notamment la loi n° 10-01 du 29 juin 2010 et le code de déontologie de la "
                     "profession, et nous nous sommes acquittés des autres responsabilités déontologiques qui nous incombent selon ces règles."),
    "suffisance": {
        "sans_reserve": "Nous estimons que les éléments probants que nous avons obtenus sont suffisants et appropriés pour fonder notre opinion.",
        "avec_reserve": "Nous estimons que les éléments probants que nous avons obtenus sont suffisants et appropriés pour fonder notre opinion avec réserve.",
        "defavorable": "Nous estimons que les éléments probants que nous avons obtenus sont suffisants et appropriés pour fonder notre opinion défavorable.",
    },
    "probleme_a_decrire": "[Décrire le problème à l'origine de l'impossibilité d'exprimer une opinion.]",
    # Observations
    "renvoi_note": " (note {note} de l'annexe)",
    "opinion_non_modifiee": "Notre opinion n'est pas modifiée à l'égard de ce point.",
    # Questions clés
    "qc_intro": ("Les questions clés de l'audit sont les questions qui, selon notre jugement professionnel, ont été les plus importantes "
                 "dans l'audit des états financiers de l'exercice. Ces questions ont été traitées dans le contexte de notre audit des "
                 "états financiers pris dans leur ensemble et aux fins de la formation de notre opinion sur ceux-ci ; nous n'exprimons "
                 "pas une opinion distincte sur ces questions."),
    "qc_intro_modifiee": (" Outre le problème décrit dans la section « {titre_f} », nous avons déterminé que les questions décrites "
                          "ci-après constituent les questions clés de l'audit à communiquer dans notre rapport."),
    "qc_aucune": "Nous avons déterminé qu'il n'y a pas de questions clés de l'audit à communiquer dans notre rapport.",
    "qc_aucune_autre": "Nous avons déterminé qu'il n'y a pas d'autres questions clés de l'audit à communiquer dans notre rapport.",
    "qc_raison": "Raison pour laquelle cette question est considérée comme clé : ",
    "qc_reponse": "Réponse apportée dans le cadre de notre audit : ",
    # Responsabilités
    "direction": ("La direction est responsable de la préparation et de la présentation sincère des états financiers conformément au "
                  "système comptable financier, ainsi que du contrôle interne qu'elle considère comme nécessaire pour permettre la "
                  "préparation d'états financiers exempts d'anomalies significatives, que celles-ci résultent de fraudes ou d'erreurs."
                  "\n\nLors de la préparation des états financiers, c'est à la direction qu'il incombe d'évaluer la capacité de l'entité "
                  "à poursuivre son exploitation, de communiquer, le cas échéant, les questions relatives à la continuité de l'exploitation "
                  "et d'appliquer le principe comptable de continuité d'exploitation, sauf si elle a l'intention de liquider l'entité ou "
                  "de cesser son activité, ou si aucune autre solution réaliste ne s'offre à elle."),
    "arrete_le": " Les états financiers ont été arrêtés par {organe} le {date}.",
    "arrete": " Les états financiers ont été arrêtés par {organe}.",
    "gerance_sarl": ("\n\nConformément à l'article 584 du code de commerce, le gérant établit l'inventaire, les comptes annuels et "
                     "le rapport de gestion, et les soumet à l'approbation des associés dans un délai de six mois à compter de la "
                     "clôture de l'exercice, accompagnés du rapport du commissaire aux comptes."),
    "auditeur_impossibilite": ("Notre responsabilité est de conduire un audit des états financiers selon les normes algériennes d'audit et de "
                               "délivrer un rapport. Toutefois, en raison du problème décrit dans la section « Fondement de l'impossibilité "
                               "d'exprimer une opinion », nous n'avons pas pu obtenir les éléments probants suffisants et appropriés pour fonder "
                               "une opinion d'audit sur ces états financiers.\n\nNous sommes indépendants de l'entité conformément aux règles "
                               "d'éthique et de déontologie applicables en Algérie, et nous nous sommes acquittés des autres responsabilités "
                               "déontologiques qui nous incombent selon ces règles."),
    "auditeur": (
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
    ),
    "auditeur_qc": ("\n\nParmi les questions communiquées aux responsables de la gouvernance, nous déterminons quelles ont été les plus "
                    "importantes dans l'audit des états financiers de l'exercice : ce sont les questions clés de l'audit, que nous "
                    "décrivons dans notre rapport."),
    # Partie 2
    "verif": ("Nous avons également procédé, conformément aux normes de la profession applicables en Algérie, aux vérifications "
              "spécifiques prévues par la loi.\n\nNous n'avons pas d'observation à formuler sur la sincérité et la concordance avec "
              "les états financiers des informations données dans le rapport de gestion établi par {organe} et dans les documents "
              "adressés {destinataires} sur la situation financière et les états financiers."),
    "dest_sarl": "aux associés en application de l'article 585 du code de commerce",
    "dest_autres": "aux actionnaires ou associés",
    "irreg": ("Nous n'avons pas relevé d'irrégularités ou d'inexactitudes sans incidence sur les états financiers qui appelleraient "
              "une mention de notre part."),
    "info_cp": ("Nous portons à votre connaissance que les capitaux propres de l'entité sont devenus inférieurs au quart du capital "
                "social. Les dispositions du code de commerce relatives à cette situation trouvent à s'appliquer."),
    "info_delai": ("Nous signalons que le calendrier d'arrêté des comptes et de réunion de l'assemblée n'a pas permis le respect des "
                   "délais légaux de mise à disposition de notre rapport."),
    "info_aucune": ("Nous n'avons pas d'autres informations à porter à votre connaissance en application des dispositions légales "
                    "et réglementaires."),
    # Rapport spécial
    "sp_introduction": "Objet du rapport",
    "sp_intro": ("En notre qualité de commissaire aux comptes de {nom}, nous vous présentons notre rapport sur les conventions visées "
                 "par {article}, pour l'exercice clos le {fin}."),
    "sp_intro_sarl": (" Le code de commerce ne prévoyant pas de régime de conventions réglementées pour cette forme de société, le "
                      "présent rapport est établi en application des clauses statutaires."),
    "sp_intro_suite": ("\n\nIl ne nous appartient pas de rechercher l'existence éventuelle de telles conventions, mais de vous communiquer, "
                       "sur la base des informations qui nous ont été données, les caractéristiques et les modalités essentielles de "
                       "celles dont nous avons été avisés ou que nous aurions découvertes à l'occasion de notre mission, sans avoir à "
                       "nous prononcer sur leur utilité et leur bien-fondé. Il vous appartient d'apprécier l'intérêt qui s'attachait à "
                       "la conclusion de ces conventions en vue de leur approbation."),
    "sp_conventions": "Conventions",
    "sp_aucune": ("Nous vous informons qu'il ne nous a été donné avis d'aucune convention visée par {article}, conclue au cours de "
                  "l'exercice ou dont l'exécution se serait poursuivie au cours de l'exercice, et que nous n'en avons pas découvert à "
                  "l'occasion de notre mission."),
    "sp_nouvelles": "Conventions conclues et autorisées au cours de l'exercice",
    "sp_aucune_nouvelle": "Il ne nous a été donné avis d'aucune convention autorisée au cours de l'exercice.",
    "sp_non_autorisees": "Conventions conclues sans autorisation préalable",
    "sp_non_autorisees_intro": ("Nous vous signalons les conventions suivantes, qui n'ont pas fait l'objet de la procédure d'autorisation "
                                "préalable :\n\n"),
    "sp_anterieures": "Conventions conclues au cours d'exercices antérieurs et dont l'exécution s'est poursuivie",
    "sp_aucune_anterieure": ("Il ne nous a été donné avis d'aucune convention antérieure dont l'exécution se serait poursuivie au cours "
                             "de l'exercice."),
    "cv_personne": "Personne intéressée : {personne} ({qualite}).",
    "cv_objet": "Nature et objet : {objet}",
    "cv_modalites": "Modalités : {modalites}",
    "cv_montant": "Montant pris en compte sur l'exercice : {montant} DA ({lettres}).",
    "cv_autorisation": "Autorisation préalable : {date}.",
    "cv_autorisation_oui": "Autorisation préalable : oui.",
    "cv_non_autorisee": "Cette convention n'a pas fait l'objet d'une autorisation préalable.",
    # Mise en page
    "entete": "{nom} – Commissaire aux comptes",
    "agrement": "Agrément n° {numero}",
    "capital": "au capital de {montant} DA",
    "rc": "RC {numero}", "nif": "NIF {numero}",
    "page": "Page",
    "fait_a": "Fait à {lieu}, le {date}", "le": "Le {date}",
    "signataire": "Le commissaire aux comptes",
    "inscription": "Inscription au tableau de la Chambre nationale n° {numero}",
    "annexe": "Annexe",
    "annexe_texte": ("États financiers de l'exercice clos le {fin} (bilan, compte de résultat, tableau des flux de trésorerie, tableau "
                     "de variation des capitaux propres et annexe), paraphés par le commissaire aux comptes."),
}
