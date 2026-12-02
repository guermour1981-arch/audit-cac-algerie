"""Référentiel du dossier type de travail du commissaire aux comptes.

Structure et références reprises du « Dossier type de travail du Commissaire aux
comptes » du Conseil National de la Comptabilité (Commission Contrôle Qualité).
Chaque entrée : (référence, désignation, cadre réglementaire).
"""

DOSSIER_PERMANENT_GENERAL = [
    # I. Généralités
    ("Ga", "Fiche d'identification", "Statuts et manuel d'organisation"),
    ("Gb", "Organisme de l'entité (et/ou groupe)", "Statuts et manuel d'organisation"),
    ("Gc", "Historique de l'entité (et/ou groupe)", "Statuts et manuel d'organisation"),
    ("Gd", "Information générale sur l'activité", "Statuts et manuel d'organisation"),
    ("Ge", "Description des principaux cycles de gestion", "Statuts et manuel d'organisation"),
    ("Gf", "Position de la société dans la branche et sur le marché", "Statuts et manuel d'organisation"),
    ("Gg", "Clientèle et politique commerciale", "Statuts et manuel d'organisation"),
    ("Gh", "Publications (coupures de presse, supports informatiques)", "Documentation et informations générales"),
    ("Gi", "Coordonnées des conseils extérieurs", "Documentation et informations générales"),
    # II. Juridique, fiscal et social
    ("Ja", "Statuts et autres documents de nature juridique", "Art. 595 et 607 du code de commerce"),
    ("Jb", "Extrait du registre de commerce", ""),
    ("Jc", "Structure du capital", "Art. 594, 687, 691, 709 et 712 du code de commerce"),
    ("Jd", "Liste des actionnaires et nombre d'actions", "Art. 674 du code de commerce"),
    ("Je", "Tableau des membres des organes de gestion", "Art. 609 à 612 du code de commerce"),
    ("Jf", "Décisions de nomination des commissaires aux comptes", "Art. 715 bis 4 du code de commerce"),
    ("Jg", "Extraits de procès-verbaux de conseils", "Dispositions du code de commerce"),
    ("Jh", "Extraits de procès-verbaux des assemblées", "Dispositions du code de commerce"),
    ("Ji", "Conventions réglementées", "Dispositions du code de commerce"),
    ("Jj", "Actions de garantie", "Dispositions du code de commerce"),
    ("Jk", "Traités de fusion", "Dispositions du code de commerce"),
    ("Fa", "Statut fiscal (fiche signalétique)", "Codes des impôts"),
    ("Fb", "Existence fiscale", "Codes des impôts"),
    ("Fc", "Déclarations fiscales", "Codes des impôts"),
    ("Fd", "Contentieux fiscaux, derniers redressements", "Codes des impôts"),
    ("Fe", "Agréments de régime fiscal ou social particulier", "Codes des impôts"),
    ("Sa", "Fiche signalétique sociale", "Dispositions parafiscales et sociales"),
    ("Sb", "Déclarations sociales", "Dispositions parafiscales et sociales"),
    ("Sc", "Contentieux sociaux, derniers redressements", "Dispositions parafiscales et sociales"),
    ("Ca", "Baux", "Code de commerce et droit civil"),
    ("Cb", "Assurances", "Code de commerce et droit civil"),
    ("Cc", "Brevets et licences", "Code de commerce et droit civil"),
    ("Cd", "Prêts", "Code de commerce et droit civil"),
    ("Ce", "Emprunts, leasing et crédits-baux", "Code de commerce et droit civil"),
    ("Cf", "Redevances", "Code de commerce et droit civil"),
    ("Cg", "Subventions", "Code de commerce et droit civil"),
    # III. Comptable
    ("CO/Pa", "Principes comptables", "Loi n° 07-11 du 25/11/2007"),
    ("CO/Pb", "Règles de présentation", "Loi n° 07-11 du 25/11/2007"),
    ("CO/Pc", "Règles d'évaluation", "Loi n° 07-11 du 25/11/2007"),
    ("CO/Pd", "Liasses de consolidation à utiliser", "Loi n° 07-11 du 25/11/2007"),
    ("CO/Pe", "Plans et guides comptables utilisés", "Loi n° 07-11 du 25/11/2007"),
    ("CO/Pf", "Procédures comptables", "Loi n° 07-11 du 25/11/2007"),
    ("CO/Pg", "Logiciels comptables utilisés", "Décret exécutif n° 09-110 du 07/04/2009"),
    ("CO/Ph", "Matériel informatique utilisé", "Décret exécutif n° 09-110 du 07/04/2009"),
    ("CO/Pi", "Organigramme des services comptables", "Loi n° 07-11 du 25/11/2007"),
    ("CO/Pj", "Volume des opérations par nature", "Loi n° 07-11 du 25/11/2007"),
    ("CO/Pk", "Comptes annuels des trois derniers exercices", "Loi n° 07-11 du 25/11/2007"),
    ("CO/Pl", "Politique financière", "Politiques, stratégies et budgets"),
    ("CO/Pm", "Situation de trésorerie et de financement", "Politiques, stratégies et budgets"),
    ("CO/Pn", "Ratios de structure et de gestion significatifs", "Politiques, stratégies et budgets"),
    ("CO/Aa", "Contrôle indiciaire", "Code de commerce, réglementation fiscale et statuts"),
    ("CO/Ab", "Historique des capitaux propres", "Code de commerce, réglementation fiscale et statuts"),
    ("CO/Ac", "Historique des provisions réglementées", "Code de commerce, réglementation fiscale et statuts"),
    ("CO/Ad", "Obligations fiscales consécutives à des fusions", "Dispositions fiscales"),
    # IV. Rapports de contrôles
    ("RCa", "Rapport d'audit contractuel s'il existe", "Loi n° 10-01 du 29/06/2010"),
    ("RCb", "Rapport général du commissaire aux comptes", "Loi n° 10-01 ; arrêté du MF du 24/06/2013"),
    ("RCc", "Autres rapports du commissaire aux comptes", "Loi n° 10-01 ; arrêté du MF du 24/06/2013"),
    ("RCd", "Rapport sur le contrôle interne élaboré par la société", "Loi n° 10-01 ; arrêté du MF du 24/06/2013"),
    ("RCe", "Rapports d'investigation et d'audit réalisés par la société", "Loi n° 10-01 du 29/06/2010"),
    ("RCf", "Rapport d'audit interne", ""),
]

DOSSIER_PERMANENT_ORGANISATION = [
    ("OR1", "Connaissance du contrôle interne", ""),
    ("OR2", "Organigrammes, environnement du contrôle interne, manuel de procédures", "NAA 315 §12 à 17"),
    ("OR3", "Connaissance de l'environnement informatique", "NAA 315 §18"),
    ("OR4", "Plan et organisation de la mission", "NAA 315 §10"),
    ("OR5", "Ventes – clients", ""),
    ("OR6", "Immobilisations financières", ""),
    ("OR7", "Achats – fournisseurs", ""),
    ("OR8", "Immobilisations", ""),
    ("OR9", "Production – stock", ""),
    ("OR10", "Personnel", ""),
    ("OR11", "Trésorerie", ""),
    ("OR12", "Production de l'information financière", ""),
    ("OR13", "Fonds propres, provisions, autres", ""),
    ("OR14", "Emprunts et dettes financières", ""),
]

# Dossier annuel de révision : (référence, section, préfixes de comptes SCF concernés)
DOSSIER_ANNUEL = [
    ("ARA", "États financiers", []),
    ("ARB", "Ventes et comptes clients", ["41", "70"]),
    ("ARC", "Stocks et variations des stocks", ["3", "603", "72"]),
    ("ARD", "Immobilisations corporelles et incorporelles", ["20", "21", "22", "23", "28", "29", "68"]),
    ("ARE", "Trésorerie", ["5"]),
    ("ARF", "Immobilisations financières", ["26", "27"]),
    ("ARG", "Achats – fournisseurs / comptes rattachés", ["38", "40", "60", "61", "62"]),
    ("ARH", "Personnel", ["42", "43", "63"]),
    ("ARI", "Emprunts et dettes financières", ["16", "46", "66"]),
    ("ARJ", "Capitaux propres", ["10", "11", "12", "13", "18"]),
    ("ARK", "Opérations en devises", []),
    ("ARL", "Impôts et taxes", ["44", "64", "69"]),
    ("ARM", "Autres actifs", ["45", "47", "48"]),
    ("ARN", "Autres passifs", ["15", "17"]),
    ("ARO", "Autres produits et charges", ["65", "67", "74", "75", "76", "77", "78"]),
    ("ARP", "Inter filiales – comptes courants – parties liées", ["45"]),
    ("ARQ", "Autres – divers", []),
]

DOSSIER_CAC = [
    ("C01", "Questionnaire nouveau mandat", "NAA 220"),
    ("C02", "Communication écrite avec le prédécesseur", "Art. 15 du code de déontologie du CAC"),
    ("C03", "Lettre d'acceptation de mandat", "Art. 14 du décret exécutif n° 11-32 ; NAA 210"),
    ("C04", "Lettre de mission", "Art. 7 et 8 du code de déontologie du CAC ; NAA 210"),
    ("C05", "Notification de mandat au CCQ", "Art. 30 de la loi 10-01"),
    ("C06", "Déclaration d'indépendance", "Art. 715 bis 6 du code de commerce ; art. 64 de la loi 10-01"),
    ("C07", "Questionnaire fraude", "NAA 240"),
    ("C08", "Questionnaire expert-comptable", "NAA 620"),
    ("C09", "Plan de mission et planification", "Art. 35 de la loi 10-01 ; NAA 300"),
    ("C10", "Compte rendu de prise de connaissance de l'entreprise", ""),
    ("C11", "Questionnaire seuil de signification", "NAA 315 et NAA 320"),
    ("C12", "Ratios clés", "NAA 520"),
    ("C13", "Questionnaire contrôle de l'annexe", "Arrêté du MF du 26/07/2008, chapitre 5"),
    ("C14", "Déclaration de la direction", "NAA 580"),
    ("C15", "Questionnaire de fin de mission", ""),
    ("C16", "Questionnaire préparation des rapports", ""),
    ("C17", "Compte rendu et rapport de mission", "Décret exécutif n° 11-202 ; arrêté du MF fixant les normes des rapports"),
    ("C18", "Mise à jour du dossier permanent", ""),
]

DOSSIERS = {
    "PG": ("Dossier permanent – Général", DOSSIER_PERMANENT_GENERAL),
    "PO": ("Dossier permanent – Organisation", DOSSIER_PERMANENT_ORGANISATION),
    "AR": ("Dossier annuel de révision", [(r, d, "") for r, d, _ in DOSSIER_ANNUEL]),
    "CAC": ("Dossier du commissaire aux comptes", DOSSIER_CAC),
}


def toutes_les_references():
    """Liste (code dossier, référence, désignation, cadre) de toutes les pièces."""
    for code, (_, entrees) in DOSSIERS.items():
        for ref, designation, cadre in entrees:
            yield code, ref, designation, cadre


def section_annuelle_pour_compte(numero):
    """Section du dossier annuel (ARB…ARQ) correspondant à un numéro de compte SCF.

    Le préfixe le plus long l'emporte (ex. 603 → ARC plutôt que 60 → ARG).
    """
    numero = str(numero)
    meilleure, longueur = "ARQ", 0
    for ref, _, prefixes in DOSSIER_ANNUEL:
        for p in prefixes:
            if numero.startswith(p) and len(p) > longueur:
                meilleure, longueur = ref, len(p)
    return meilleure
