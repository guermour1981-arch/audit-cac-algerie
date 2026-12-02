"""Revue analytique (NAA 520 ; feuille C12 « Ratios clés » du dossier type CNC).

Compare la balance de clôture N à celle de N-1 par rubrique du SCF, signale les variations
significatives au regard du seuil de planification, et calcule les ratios de structure et de gestion.

Source N-1 : la balance de la mission précédente si elle a été importée ; à défaut, les soldes
d'ouverture de la balance N (comptes de bilan seulement, le compte de résultat N-1 restant inconnu).
"""
from dataclasses import dataclass
from decimal import Decimal

from comptabilite.etats import agreger
from dossiers.referentiel import section_annuelle_pour_compte

ZERO = Decimal("0")
CENT = Decimal("100")
JOURS = Decimal("360")

# (code, libellé, préfixes SCF, sens normal). Le préfixe le plus long l'emporte.
RUBRIQUES = [
    # Bilan – actif
    ("IMMO_INCORP", "Immobilisations incorporelles (nettes)", ["20", "280", "290"], "debit"),
    ("IMMO_CORP", "Immobilisations corporelles et en cours (nettes)",
     ["21", "22", "23", "281", "282", "283", "291", "292", "293"], "debit"),
    ("IMMO_FIN", "Immobilisations financières (nettes)", ["26", "27", "296", "297"], "debit"),
    ("STOCKS", "Stocks et encours (nets)", ["3"], "debit"),
    ("CLIENTS", "Clients et comptes rattachés (nets)", ["41", "491"], "debit"),
    ("TRESORERIE", "Trésorerie", ["5"], "debit"),
    # Bilan – passif
    ("CAPITAUX_PROPRES", "Capitaux propres (résultat de l'exercice inclus)", ["10", "11", "12"], "credit"),
    ("DIFFERES", "Subventions, produits différés et impôts différés", ["13"], "credit"),
    ("PROVISIONS", "Provisions et produits constatés d'avance", ["15"], "credit"),
    ("EMPRUNTS", "Emprunts et dettes financières", ["16", "17"], "credit"),
    ("FOURNISSEURS", "Fournisseurs et comptes rattachés", ["40"], "credit"),
    ("PERSONNEL", "Personnel et organismes sociaux", ["42", "43"], "credit"),
    ("ETAT", "État, collectivités et organismes publics", ["44"], "credit"),
    ("AUTRES_TIERS", "Groupe, associés et autres tiers", ["45", "46", "47", "48", "49"], "credit"),
    ("LIAISONS", "Comptes de liaison", ["18"], "credit"),
    # Compte de résultat – produits
    ("CA", "Chiffre d'affaires", ["70"], "credit"),
    ("PRODUCTION", "Production stockée et immobilisée", ["72", "73"], "credit"),
    ("SUBVENTIONS", "Subventions d'exploitation", ["74"], "credit"),
    ("AUTRES_PRODUITS", "Autres produits opérationnels", ["75"], "credit"),
    ("PRODUITS_FIN", "Produits financiers", ["76"], "credit"),
    ("EXTRA_PRODUITS", "Éléments extraordinaires (produits)", ["77"], "credit"),
    ("REPRISES", "Reprises sur pertes de valeur et provisions", ["78"], "credit"),
    # Compte de résultat – charges
    ("ACHATS", "Achats consommés", ["60"], "debit"),
    ("SERVICES", "Services extérieurs et autres consommations", ["61", "62"], "debit"),
    ("CHARGES_PERSONNEL", "Charges de personnel", ["63"], "debit"),
    ("IMPOTS_TAXES", "Impôts, taxes et versements assimilés", ["64"], "debit"),
    ("AUTRES_CHARGES", "Autres charges opérationnelles", ["65"], "debit"),
    ("CHARGES_FIN", "Charges financières", ["66"], "debit"),
    ("EXTRA_CHARGES", "Éléments extraordinaires (charges)", ["67"], "debit"),
    ("DOTATIONS", "Dotations aux amortissements, provisions et pertes de valeur", ["68"], "debit"),
    ("IMPOT_RESULTAT", "Impôts sur les résultats", ["69"], "debit"),
]
LIBELLES = {code: libelle for code, libelle, _, _ in RUBRIQUES}


def rubrique_du_compte(compte):
    meilleure, longueur = None, 0
    for code, _, prefixes, _ in RUBRIQUES:
        for p in prefixes:
            if compte.startswith(p) and len(p) > longueur:
                meilleure, longueur = code, len(p)
    if meilleure:
        return meilleure
    return f"AUTRES_{compte[:1]}"


def _classe(code):
    if code in LIBELLES:
        return next(prefixes[0][:1] for c, _, prefixes, _ in RUBRIQUES if c == code)
    return code[-1:]


def est_bilan(code):
    return _classe(code) in "12345"


@dataclass
class LigneComparatif:
    code: str
    libelle: str
    n: Decimal
    n1: Decimal | None
    comptes: list
    section: str
    bilan: bool

    @property
    def ecart(self):
        return None if self.n1 is None else self.n - self.n1

    @property
    def variation(self):
        """Variation relative en %, None si N-1 est nul ou inconnu."""
        if self.n1 is None or self.n1 == 0:
            return None
        return (self.n - self.n1) / abs(self.n1) * CENT


def _sens(code):
    for c, _, _, sens in RUBRIQUES:
        if c == code:
            return sens
    return "debit" if _classe(code) in "2356" else "credit"


def soldes_n1(mission, balance):
    """(soldes signés N-1 par compte, libellé de la source, compte de résultat N-1 disponible ?)."""
    precedente = mission.mission_precedente
    if precedente is not None:
        lignes = list(precedente.balance.all())
        if lignes:
            return ({l.compte: l.solde_cloture for l in lignes},
                    f"balance de clôture de l'exercice {precedente.annee}", True)
    if balance:
        return ({l.compte: l.solde_ouverture for l in balance if l.compte[:1] in "12345"},
                "soldes d'ouverture de la balance N (bilan seulement)", False)
    return {}, "aucune", False


def comparatif(mission, balance):
    """Lignes du comparatif N / N-1 par rubrique, dans l'ordre de RUBRIQUES."""
    n1, source, resultat_n1 = soldes_n1(mission, balance)
    cumuls = {}
    for compte, solde in [(l.compte, l.solde_cloture) for l in balance]:
        r = cumuls.setdefault(rubrique_du_compte(compte), {"n": ZERO, "n1": ZERO, "comptes": set()})
        r["n"] += solde
        r["comptes"].add(compte)
    for compte, solde in n1.items():
        r = cumuls.setdefault(rubrique_du_compte(compte), {"n": ZERO, "n1": ZERO, "comptes": set()})
        r["n1"] += solde
        r["comptes"].add(compte)
    # Comme dans les états financiers, le résultat de l'exercice (classes 6 et 7) fait partie des capitaux
    # propres tant qu'il n'est pas porté au compte 12.
    for cle, soldes in (("n", {l.compte: l.solde_cloture for l in balance}), ("n1", n1)):
        if not any(c.startswith("12") and s for c, s in soldes.items()):
            resultat = sum((s for c, s in soldes.items() if c[:1] in "67"), ZERO)
            if resultat:
                cumuls.setdefault("CAPITAUX_PROPRES", {"n": ZERO, "n1": ZERO, "comptes": set()})[cle] += resultat
    ordre = [c for c, _, _, _ in RUBRIQUES] + sorted(c for c in cumuls if c not in LIBELLES)
    lignes = []
    for code in ordre:
        if code not in cumuls:
            continue
        r = cumuls[code]
        signe = 1 if _sens(code) == "debit" else -1
        bilan = est_bilan(code)
        n1_connu = bilan or resultat_n1
        comptes = sorted(r["comptes"])
        lignes.append(LigneComparatif(
            code=code,
            libelle=LIBELLES.get(code, f"Autres comptes de la classe {code[-1:]}"),
            n=r["n"] * signe,
            n1=(r["n1"] * signe) if n1_connu else None,
            comptes=comptes,
            section=section_annuelle_pour_compte(comptes[0]) if comptes else "",
            bilan=bilan,
        ))
    return lignes, source


def variations_significatives(lignes, seuil):
    """Rubriques dont la variation dépasse à la fois le seuil de planification et le pourcentage retenu."""
    if seuil is None:
        return []
    retenues = []
    for l in lignes:
        if l.ecart is None or abs(l.ecart) < seuil.seuil_planification:
            continue
        if l.variation is not None and abs(l.variation) < seuil.variation_significative:
            continue
        retenues.append(l)
    return retenues


# --- Ratios ---------------------------------------------------------------------------------

def _somme(soldes, prefixes, sens="debit"):
    total = sum((s for c, s in soldes.items() if any(c.startswith(p) for p in prefixes)), ZERO)
    return total if sens == "debit" else -total


def _div(a, b, facteur=Decimal("1")):
    if b in (None, ZERO) or a is None:
        return None
    return a / b * facteur


def ratios_depuis_soldes(soldes, avec_resultat=True):
    """Ratios de structure et de gestion. soldes : solde signé par compte (positif = débiteur)."""

    class _L:
        def __init__(self, compte, solde):
            self.compte = compte
            self.cloture_debit, self.cloture_credit = (solde, ZERO) if solde >= 0 else (ZERO, -solde)

    a = agreger([_L(c, s) for c, s in soldes.items()])
    ca = a.chiffre_affaires if avec_resultat else None
    achats = _somme(soldes, ["60"]) if avec_resultat else None
    consommations = _somme(soldes, ["60", "61", "62"]) if avec_resultat else None
    clients = _somme(soldes, ["41", "491"])
    fournisseurs = _somme(soldes, ["40"], "credit")
    stocks = _somme(soldes, ["3"])
    dettes_fin = _somme(soldes, ["16", "17"], "credit")
    actif_courant = a.stocks + a.tiers_actif + a.tresorerie_actif
    passif_courant = a.tiers_passif + a.tresorerie_passif
    # Sur des soldes d'ouverture, le résultat N-1 figure encore au compte 12 : a.capitaux_propres reste juste.
    capitaux_propres = a.capitaux_propres
    return {
        "marge_brute": _div(ca - achats, ca, CENT) if avec_resultat else None,
        "marge_nette": _div(a.resultat, ca, CENT) if avec_resultat else None,
        "valeur_ajoutee": _div(ca - consommations, ca, CENT) if avec_resultat else None,
        "delai_clients": _div(clients, ca, JOURS) if avec_resultat else None,
        "delai_fournisseurs": _div(fournisseurs, consommations, JOURS) if avec_resultat else None,
        "rotation_stocks": _div(stocks, achats, JOURS) if avec_resultat else None,
        "liquidite_generale": _div(actif_courant, passif_courant),
        "autonomie_financiere": _div(capitaux_propres, a.total_passif, CENT),
        "endettement": _div(dettes_fin, capitaux_propres),
    }


RATIOS = [
    # (code, libellé, unité, formule)
    ("marge_brute", "Taux de marge brute", "%", "(CA − achats consommés) / CA"),
    ("valeur_ajoutee", "Taux de valeur ajoutée", "%", "(CA − comptes 60 à 62) / CA"),
    ("marge_nette", "Taux de résultat net", "%", "Résultat net / CA"),
    ("delai_clients", "Délai de recouvrement clients", "jours", "Clients nets / CA HT × 360"),
    ("delai_fournisseurs", "Délai de paiement fournisseurs", "jours", "Fournisseurs / comptes 60 à 62 × 360"),
    ("rotation_stocks", "Durée de rotation des stocks", "jours", "Stocks nets / achats consommés × 360"),
    ("liquidite_generale", "Liquidité générale", "", "Actif courant / passif courant"),
    ("autonomie_financiere", "Autonomie financière", "%", "Capitaux propres / total du bilan"),
    ("endettement", "Endettement financier", "", "Dettes financières / capitaux propres"),
]


def ratios(mission, balance):
    """Liste de dicts {code, libelle, unite, formule, n, n1} pour l'écran et la feuille C12."""
    n = ratios_depuis_soldes({l.compte: l.solde_cloture for l in balance}) if balance else {}
    soldes_prec, _, resultat_n1 = soldes_n1(mission, balance)
    n1 = ratios_depuis_soldes(soldes_prec, avec_resultat=resultat_n1) if soldes_prec else {}
    return [
        {"code": code, "libelle": libelle, "unite": unite, "formule": formule,
         "n": n.get(code), "n1": n1.get(code)}
        for code, libelle, unite, formule in RATIOS
    ]
