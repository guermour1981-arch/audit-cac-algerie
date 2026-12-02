"""Montants en lettres, en français (règles de l'orthographe traditionnelle).

- « et » devant un : vingt et un … soixante et onze ; pas de « et » pour quatre-vingt-un ;
- vingt et cent prennent un s quand ils sont multipliés et terminent le nombre (quatre-vingts, deux cents) ;
- mille est invariable ; million et milliard s'accordent.
"""
from decimal import ROUND_HALF_UP, Decimal

UNITES = ["zéro", "un", "deux", "trois", "quatre", "cinq", "six", "sept", "huit", "neuf", "dix",
          "onze", "douze", "treize", "quatorze", "quinze", "seize", "dix-sept", "dix-huit", "dix-neuf"]
DIZAINES = {2: "vingt", 3: "trente", 4: "quarante", 5: "cinquante", 6: "soixante"}


def _moins_de_cent(n, final=True):
    if n < 20:
        return UNITES[n]
    d, u = divmod(n, 10)
    if d in (7, 9):  # soixante-dix…, quatre-vingt-dix…
        base = "soixante" if d == 7 else "quatre-vingt"
        reste = 10 + u
        if d == 7 and u == 1:
            return "soixante et onze"
        return f"{base}-{UNITES[reste]}"
    if d == 8:
        if u == 0:
            return "quatre-vingts" if final else "quatre-vingt"
        return f"quatre-vingt-{UNITES[u]}"
    if u == 0:
        return DIZAINES[d]
    if u == 1:
        return f"{DIZAINES[d]} et un"
    return f"{DIZAINES[d]}-{UNITES[u]}"


def _moins_de_mille(n, final=True):
    c, r = divmod(n, 100)
    morceaux = []
    if c:
        if c == 1:
            morceaux.append("cent")
        else:
            morceaux.append(f"{UNITES[c]} cent{'s' if r == 0 and final else ''}")
    if r:
        morceaux.append(_moins_de_cent(r, final))
    return " ".join(morceaux)


def entier_en_lettres(n):
    n = int(n)
    if n < 0:
        return "moins " + entier_en_lettres(-n)
    if n == 0:
        return "zéro"
    morceaux = []
    for valeur, singulier, pluriel in ((10**9, "milliard", "milliards"), (10**6, "million", "millions")):
        q, n = divmod(n, valeur)
        if q:
            morceaux.append(f"{entier_en_lettres(q)} {singulier if q == 1 else pluriel}")
    q, n = divmod(n, 1000)
    if q:
        morceaux.append("mille" if q == 1 else f"{_moins_de_mille(q, final=False)} mille")
    if n:
        morceaux.append(_moins_de_mille(n))
    return " ".join(morceaux)


def montant_en_lettres(montant):
    """1234567.5 → « un million deux cent trente-quatre mille cinq cent soixante-sept dinars algériens et cinquante centimes »."""
    montant = Decimal(montant).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    negatif = montant < 0
    montant = abs(montant)
    dinars = int(montant)
    centimes = int((montant - dinars) * 100)
    texte = entier_en_lettres(dinars)
    # « un million de dinars », « deux millions de dinars »
    de = " de" if dinars and dinars % 10**6 == 0 else ""
    texte += f"{de} dinar{'s' if dinars > 1 else ''} algérien{'s' if dinars > 1 else ''}"
    if centimes:
        texte += f" et {entier_en_lettres(centimes)} centime{'s' if centimes > 1 else ''}"
    return ("moins " if negatif else "") + texte
