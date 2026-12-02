"""Reconstitution simplifiée des agrégats SCF à partir de la balance.

Règles (plan de comptes SCF) :
- classes 1 à 5 : comptes de bilan ; classes 6 et 7 : charges et produits ;
- comptes 28, 29, 39, 49, 59 : amortissements et pertes de valeur, en déduction de l'actif ;
- comptes de tiers (4) et de trésorerie (5) : à l'actif s'ils sont débiteurs, au passif s'ils sont créditeurs ;
- résultat = produits (7) − charges (6), y compris l'impôt (69).

Ces agrégats servent aux contrôles de cohérence et de concordance avec la liasse.
Ils ne remplacent pas les états financiers établis par l'entité.
"""
from dataclasses import dataclass, field
from decimal import Decimal

ZERO = Decimal("0")
CORRECTIFS_ACTIF = ("28", "29", "39", "49", "59")


@dataclass
class Agregats:
    actif_immobilise: Decimal = ZERO
    stocks: Decimal = ZERO
    tiers_actif: Decimal = ZERO
    tresorerie_actif: Decimal = ZERO
    capitaux_propres_hors_resultat: Decimal = ZERO
    passifs_non_courants: Decimal = ZERO
    tiers_passif: Decimal = ZERO
    tresorerie_passif: Decimal = ZERO
    charges: Decimal = ZERO
    produits: Decimal = ZERO
    chiffre_affaires: Decimal = ZERO
    capital: Decimal = ZERO
    impots_resultat: Decimal = ZERO  # comptes 69 (impôts sur les résultats et assimilés)
    compte_resultat_bilan: Decimal = ZERO  # solde créditeur du compte 12, s'il est déjà affecté
    details: dict = field(default_factory=dict)

    @property
    def resultat(self):
        return self.produits - self.charges

    @property
    def resultat_avant_impot(self):
        return self.resultat + self.impots_resultat

    @property
    def total_actif(self):
        return self.actif_immobilise + self.stocks + self.tiers_actif + self.tresorerie_actif

    @property
    def capitaux_propres(self):
        # Si le résultat est déjà porté au compte 12, il est inclus dans « hors résultat ».
        if self.compte_resultat_bilan:
            return self.capitaux_propres_hors_resultat
        return self.capitaux_propres_hors_resultat + self.resultat

    @property
    def total_passif(self):
        return self.capitaux_propres + self.passifs_non_courants + self.tiers_passif + self.tresorerie_passif


def agreger(lignes, solde="cloture"):
    """lignes : itérable de LigneBalance (ou objets ayant compte, cloture_debit…)."""
    a = Agregats()
    for l in lignes:
        if solde == "cloture":
            s = l.cloture_debit - l.cloture_credit
        else:
            s = l.ouverture_debit - l.ouverture_credit
        c = l.compte
        classe = c[:1]
        if classe == "2":
            a.actif_immobilise += s  # 28/29 créditeurs viennent en déduction
        elif classe == "3":
            a.stocks += s
        elif classe == "4":
            if c.startswith("49"):
                a.tiers_actif += s
            elif s >= 0:
                a.tiers_actif += s
            else:
                a.tiers_passif += -s
        elif classe == "5":
            if c.startswith("59"):
                a.tresorerie_actif += s
            elif s >= 0:
                a.tresorerie_actif += s
            else:
                a.tresorerie_passif += -s
        elif classe == "1":
            if c[:2] in {"10", "11", "12"}:
                a.capitaux_propres_hors_resultat += -s
                if c.startswith("101"):
                    a.capital += -s
                if c.startswith("12"):
                    a.compte_resultat_bilan += -s
            else:
                a.passifs_non_courants += -s
        elif classe == "6":
            a.charges += s
            if c.startswith("69"):
                a.impots_resultat += s
        elif classe == "7":
            a.produits += -s
            if c.startswith("70"):
                a.chiffre_affaires += -s
    return a


def correspondance_liasse(a):
    """Valeur reconstituée pour chaque poste de la liasse (mêmes codes que liasse.POSTES)."""
    return {
        "TOTAL_ACTIF": a.total_actif,
        "TOTAL_PASSIF": a.total_passif,
        "CAPITAUX_PROPRES": a.capitaux_propres,
        "CAPITAL": a.capital,
        "CHIFFRE_AFFAIRES": a.chiffre_affaires,
        "RESULTAT_NET": a.resultat,
    }
