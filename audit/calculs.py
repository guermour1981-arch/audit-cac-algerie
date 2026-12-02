"""Calculs du moteur d'audit : seuil de signification, revue analytique, ratios.

Tout est calculé à partir des lignes de balance (objets ayant compte, ouverture_*, cloture_*).
Aucune dépendance aux vues : ces fonctions sont testées seules.

Références :
- NAA 320 « Caractère significatif lors de la planification et de la réalisation d'un audit »
  (décision n° 150 du 11/10/2016) : la norme impose de fixer et de documenter un seuil,
  mais ne fixe pas de pourcentage. Les fourchettes proposées ci-dessous sont celles de la
  pratique professionnelle ; la commissaire aux comptes reste seule juge du choix.
- NAA 520 « Procédures analytiques » (décision n° 23 du 15/03/2017).
- Dossier type CNC : C11 (questionnaire seuil de signification), C12 (ratios clés).
"""
from dataclasses import dataclass, field
from decimal import ROUND_HALF_UP, Decimal

from comptabilite.etats import agreger
from dossiers.referentiel import DOSSIER_ANNUEL, section_annuelle_pour_compte

ZERO = Decimal("0")
CENT = Decimal("100")


# --- Seuil de signification ---------------------------------------------------------------

# code : (libellé, taux bas %, taux haut %, taux proposé %, observation)
BASES = {
    "resultat_avant_impot": (
        "Résultat avant impôt", Decimal("5"), Decimal("10"), Decimal("5"),
        "Base habituelle pour une entité bénéficiaire et stable. À écarter si le résultat est proche de zéro ou déficitaire.",
    ),
    "chiffre_affaires": (
        "Chiffre d'affaires", Decimal("0.5"), Decimal("2"), Decimal("1"),
        "Adaptée quand le résultat est faible, volatil ou déficitaire.",
    ),
    "total_actif": (
        "Total du bilan", Decimal("1"), Decimal("2"), Decimal("1"),
        "Adaptée aux entités patrimoniales, holdings ou en démarrage.",
    ),
    "capitaux_propres": (
        "Capitaux propres", Decimal("1"), Decimal("5"), Decimal("2"),
        "Adaptée quand les utilisateurs s'intéressent d'abord à la solidité financière.",
    ),
    "total_charges": (
        "Total des charges", Decimal("0.5"), Decimal("2"), Decimal("1"),
        "Adaptée aux associations et organismes sans but lucratif.",
    ),
}
TAUX_EXECUTION = (Decimal("50"), Decimal("75"))
TAUX_INSIGNIFIANT = (Decimal("3"), Decimal("5"))


def arrondir(montant):
    return Decimal(montant).quantize(Decimal("1"), rounding=ROUND_HALF_UP)


def somme(lignes, prefixes, solde="cloture"):
    """Solde signé (positif = débiteur) des comptes commençant par l'un des préfixes."""
    total = ZERO
    for l in lignes:
        if l.compte.startswith(tuple(prefixes)):
            if solde == "cloture":
                total += l.cloture_debit - l.cloture_credit
            else:
                total += l.ouverture_debit - l.ouverture_credit
    return total


def montants_de_base(lignes):
    """Valeur de chaque base possible, calculée depuis la balance de clôture."""
    if not lignes:
        return {}
    a = agreger(lignes)
    impot_resultat = somme(lignes, ["69"])
    return {
        "resultat_avant_impot": a.resultat + impot_resultat,
        "chiffre_affaires": a.chiffre_affaires,
        "total_actif": a.total_actif,
        "capitaux_propres": a.capitaux_propres,
        "total_charges": a.charges,
    }


@dataclass
class Seuils:
    signification: Decimal
    execution: Decimal
    insignifiant: Decimal


def calculer_seuils(montant_base, taux, taux_execution, taux_insignifiant):
    signification = arrondir(abs(montant_base) * taux / CENT)
    return Seuils(
        signification=signification,
        execution=arrondir(signification * taux_execution / CENT),
        insignifiant=arrondir(signification * taux_insignifiant / CENT),
    )


def alertes_base(code, montant_base, bases):
    """Points de vigilance sur le choix de la base (affichés, jamais bloquants)."""
    alertes = []
    if montant_base is None:
        return alertes
    if montant_base <= 0:
        alertes.append("La base retenue est nulle ou négative : le seuil est calculé sur sa valeur absolue, "
                       "ce qui est rarement pertinent. Envisager une autre base.")
    if code == "resultat_avant_impot" and bases.get("chiffre_affaires"):
        ca = bases["chiffre_affaires"]
        if ca and abs(montant_base) < ca * Decimal("0.01"):
            alertes.append("Le résultat avant impôt représente moins de 1 % du chiffre d'affaires : "
                           "un seuil fondé sur le résultat serait très bas.")
    return alertes


# --- Revue analytique -----------------------------------------------------------------------

def _soldes(lignes, solde="cloture"):
    res = {}
    for l in lignes:
        if solde == "cloture":
            s = l.cloture_debit - l.cloture_credit
        else:
            s = l.ouverture_debit - l.ouverture_credit
        res[l.compte] = res.get(l.compte, ZERO) + s
    return res


@dataclass
class LigneRevue:
    compte: str
    libelle: str
    section: str
    n: Decimal
    n1: Decimal | None
    significative: bool = False

    @property
    def variation(self):
        return None if self.n1 is None else self.n - self.n1

    @property
    def variation_pct(self):
        if self.n1 in (None, ZERO):
            return None
        return (self.n - self.n1) / abs(self.n1) * CENT


@dataclass
class SectionRevue:
    reference: str
    titre: str
    lignes: list = field(default_factory=list)

    @property
    def nb_significatives(self):
        return sum(1 for l in self.lignes if l.significative)

    @property
    def variation_absolue(self):
        return sum((abs(l.variation) for l in self.lignes if l.variation is not None), ZERO)


def est_significative(ligne, seuil_execution, seuil_variation_pct):
    """Variation à expliquer : montant ≥ seuil d'exécution ET (pourcentage ≥ seuil OU compte nouveau ou soldé)."""
    if seuil_execution is None or ligne.variation is None:
        return False
    if abs(ligne.variation) < seuil_execution:
        return False
    pct = ligne.variation_pct
    return pct is None or ligne.n == ZERO or abs(pct) >= seuil_variation_pct


def revue_analytique(balance_n, balance_n1=None, seuil_execution=None, seuil_variation_pct=Decimal("20")):
    """Compare la clôture N à N-1, compte par compte, regroupé par section du dossier annuel.

    N-1 vient de la balance de clôture de la mission précédente si elle existe ; à défaut,
    les soldes d'ouverture de N servent pour les comptes de bilan (classes 1 à 5) et
    N-1 reste inconnu pour les charges et produits.
    """
    libelles = {l.compte: l.libelle for l in balance_n}
    soldes_n = _soldes(balance_n)
    if balance_n1:
        soldes_n1 = _soldes(balance_n1)
        for l in balance_n1:
            libelles.setdefault(l.compte, l.libelle)
        source_n1 = "balance N-1"
    else:
        soldes_n1 = {c: s for c, s in _soldes(balance_n, "ouverture").items() if c[:1] in "12345"}
        source_n1 = "ouverture N"
    sections = {ref: SectionRevue(ref, titre) for ref, titre, _ in DOSSIER_ANNUEL}
    comptes = sorted(set(soldes_n) | set(soldes_n1))
    for compte in comptes:
        n = soldes_n.get(compte, ZERO)
        if balance_n1 or compte[:1] in "12345":
            n1 = soldes_n1.get(compte, ZERO)
        else:
            n1 = None
        if n == ZERO and not n1:
            continue
        ligne = LigneRevue(compte, libelles.get(compte, ""), section_annuelle_pour_compte(compte), n, n1)
        ligne.significative = est_significative(ligne, seuil_execution, seuil_variation_pct)
        sections[ligne.section].lignes.append(ligne)
    return [s for s in sections.values() if s.lignes], source_n1


# --- Ratios clés (C12) ----------------------------------------------------------------------

def _div(a, b, facteur=Decimal("1")):
    if not b:
        return None
    return a / b * facteur


def ratios(lignes):
    """Ratios clés calculés sur la balance de clôture. Renvoie {code: (libellé, valeur, unité)}."""
    if not lignes:
        return {}
    a = agreger(lignes)
    ca = a.chiffre_affaires
    clients = somme(lignes, ["41"])
    fournisseurs = -somme(lignes, ["40"])
    achats = somme(lignes, ["60", "61", "62"])
    achats_consommes = somme(lignes, ["60"])
    personnel = somme(lignes, ["63"])
    dettes_financieres = -somme(lignes, ["16", "17"])
    actif_courant = a.stocks + a.tiers_actif + a.tresorerie_actif
    passif_courant = a.tiers_passif + a.tresorerie_passif
    return {
        "marge_nette": ("Marge nette (résultat / CA)", _div(a.resultat, ca, CENT), "%"),
        "charges_personnel": ("Charges de personnel / CA", _div(personnel, ca, CENT), "%"),
        "autonomie": ("Autonomie financière (capitaux propres / total bilan)", _div(a.capitaux_propres, a.total_passif, CENT), "%"),
        "endettement": ("Endettement (dettes financières / capitaux propres)", _div(dettes_financieres, a.capitaux_propres, CENT), "%"),
        "liquidite": ("Liquidité générale (actif courant / passif courant)", _div(actif_courant, passif_courant), "×"),
        "delai_clients": ("Délai clients (sur CA hors taxes)", _div(clients, ca, Decimal("360")), "jours"),
        "delai_fournisseurs": ("Délai fournisseurs (sur achats et services)", _div(fournisseurs, achats, Decimal("360")), "jours"),
        "rotation_stocks": ("Rotation des stocks (sur achats consommés)", _div(a.stocks, achats_consommes, Decimal("360")), "jours"),
    }


def ratios_compares(balance_n, balance_n1=None):
    rn = ratios(balance_n)
    rn1 = ratios(balance_n1) if balance_n1 else {}
    res = []
    for code, (libelle, valeur, unite) in rn.items():
        precedent = rn1.get(code, (None, None, None))[1]
        res.append({"code": code, "libelle": libelle, "n": valeur, "n1": precedent, "unite": unite})
    return res
