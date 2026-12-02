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
def decimal1(valeur):
    """Nombre à une décimale, virgule décimale : 12,3. Tiret si absent."""
    if valeur in (None, ""):
        return "—"
    return f"{Decimal(valeur):.1f}".replace(".", ",")


@register.filter
def decimal2(valeur):
    if valeur in (None, ""):
        return "—"
    return f"{Decimal(valeur):.2f}".replace(".", ",")
