from decimal import Decimal

from django import template

register = template.Library()


@register.filter
def da(valeur):
    """Montant au format algérien : 1 234 567,89."""
    if valeur in (None, ""):
        return "—"
    valeur = Decimal(valeur)
    signe = "-" if valeur < 0 else ""
    entier, _, dec = f"{abs(valeur):.2f}".partition(".")
    groupes = []
    while entier:
        groupes.insert(0, entier[-3:])
        entier = entier[:-3]
    return f"{signe}{' '.join(groupes)},{dec}"


@register.filter
def cellule(valeur):
    return "" if valeur is None else valeur


@register.filter
def solde(valeur):
    """Solde signé affiché en valeur absolue suivi de D (débiteur) ou C (créditeur)."""
    if valeur in (None, ""):
        return "—"
    valeur = Decimal(valeur)
    if valeur == 0:
        return "0,00"
    return f"{da(abs(valeur))} {'D' if valeur > 0 else 'C'}"


@register.filter
def pct(valeur, decimales=1):
    """Pourcentage ou ratio à la française : 12,5."""
    if valeur in (None, ""):
        return "—"
    return f"{Decimal(valeur):.{int(decimales)}f}".replace(".", ",")
