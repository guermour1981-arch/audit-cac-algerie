"""Calcul du seuil de signification (NAA 320 ; feuille C11 du dossier type CNC).

Les fourchettes de taux sont celles de la pratique professionnelle courante. Elles ne sont pas fixées
par un texte algérien : le taux retenu relève du jugement de la commissaire aux comptes et doit être
justifié dans le dossier.
"""
from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal

from comptabilite.etats import agreger

ZERO = Decimal("0")
CENT = Decimal("100")


@dataclass(frozen=True)
class Base:
    code: str
    libelle: str
    taux_min: Decimal
    taux_max: Decimal
    taux_defaut: Decimal
    usage: str


BASES = {
    "RAI": Base("RAI", "Résultat avant impôt", Decimal("5"), Decimal("10"), Decimal("5"),
                "Entité bénéficiaire dont le résultat est stable."),
    "CA": Base("CA", "Chiffre d'affaires", Decimal("0.5"), Decimal("2"), Decimal("1"),
               "Résultat faible, déficitaire ou volatil ; entité commerciale ou industrielle."),
    "TOTAL_ACTIF": Base("TOTAL_ACTIF", "Total du bilan", Decimal("1"), Decimal("2"), Decimal("1"),
                        "Entité à forte intensité capitalistique, holding, entité en démarrage."),
    "CAPITAUX_PROPRES": Base("CAPITAUX_PROPRES", "Capitaux propres", Decimal("1"), Decimal("5"), Decimal("2"),
                             "Entité patrimoniale ou dont les utilisateurs suivent surtout la solvabilité."),
    "TOTAL_CHARGES": Base("TOTAL_CHARGES", "Total des charges", Decimal("0.5"), Decimal("2"), Decimal("1"),
                          "Association, établissement public ou entité à but non lucratif."),
}

# Seuil de planification (signification pour les travaux) et seuil des anomalies manifestement insignifiantes,
# en pourcentage du seuil de signification global.
PLANIFICATION_MIN, PLANIFICATION_MAX, PLANIFICATION_DEFAUT = Decimal("50"), Decimal("75"), Decimal("70")
NEGLIGEABLE_MIN, NEGLIGEABLE_MAX, NEGLIGEABLE_DEFAUT = Decimal("1"), Decimal("5"), Decimal("5")


def arrondi(montant):
    return montant.quantize(Decimal("1"), rounding=ROUND_HALF_UP)


def montants_des_bases(balance):
    """Montant de chaque base, calculé depuis la balance de clôture (valeur absolue)."""
    if not balance:
        return {}
    a = agreger(balance)
    return {
        "RAI": abs(a.resultat_avant_impot),
        "CA": abs(a.chiffre_affaires),
        "TOTAL_ACTIF": abs(a.total_actif),
        "CAPITAUX_PROPRES": abs(a.capitaux_propres),
        "TOTAL_CHARGES": abs(a.charges),
    }


def base_suggeree(entite, balance):
    """Base proposée par défaut ; la commissaire aux comptes reste libre d'en choisir une autre."""
    if not balance:
        return "CA"
    if entite.forme_juridique in {"ASSO", "EPIC"}:
        return "TOTAL_CHARGES"
    a = agreger(balance)
    # Un résultat avant impôt positif et d'au moins 2 % du chiffre d'affaires est jugé exploitable.
    if a.resultat_avant_impot > 0 and (not a.chiffre_affaires or a.resultat_avant_impot >= a.chiffre_affaires * Decimal("0.02")):
        return "RAI"
    if a.chiffre_affaires > 0:
        return "CA"
    return "TOTAL_ACTIF"


def calculer(montant_base, taux, taux_planification, taux_negligeable):
    """Renvoie (seuil global, seuil de planification, seuil des anomalies insignifiantes), arrondis au dinar."""
    seuil = arrondi(montant_base * taux / CENT)
    return seuil, arrondi(seuil * taux_planification / CENT), arrondi(seuil * taux_negligeable / CENT)


def tableau_des_bases(balance):
    """Pour l'écran : chaque base avec son montant et le seuil obtenu aux bornes de la fourchette."""
    montants = montants_des_bases(balance)
    lignes = []
    for code, b in BASES.items():
        m = montants.get(code)
        lignes.append({
            "base": b,
            "montant": m,
            "seuil_min": arrondi(m * b.taux_min / CENT) if m is not None else None,
            "seuil_max": arrondi(m * b.taux_max / CENT) if m is not None else None,
        })
    return lignes
