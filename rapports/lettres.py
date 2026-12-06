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


# --- Anglais ----------------------------------------------------------------------------------

EN_UNITES = ["zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "eleven", "twelve",
             "thirteen", "fourteen", "fifteen", "sixteen", "seventeen", "eighteen", "nineteen"]
EN_DIZAINES = ["", "", "twenty", "thirty", "forty", "fifty", "sixty", "seventy", "eighty", "ninety"]


def _en_moins_de_mille(n):
    c, r = divmod(n, 100)
    morceaux = []
    if c:
        morceaux.append(f"{EN_UNITES[c]} hundred")
    if r:
        if r < 20:
            texte = EN_UNITES[r]
        else:
            d, u = divmod(r, 10)
            texte = EN_DIZAINES[d] + (f"-{EN_UNITES[u]}" if u else "")
        morceaux.append(("and " if c else "") + texte)
    return " ".join(morceaux)


def entier_en_anglais(n):
    n = int(n)
    if n < 0:
        return "minus " + entier_en_anglais(-n)
    if n == 0:
        return "zero"
    morceaux = []
    for valeur, nom in ((10**9, "billion"), (10**6, "million"), (10**3, "thousand")):
        q, n = divmod(n, valeur)
        if q:
            morceaux.append(f"{_en_moins_de_mille(q)} {nom}")
    if n:
        morceaux.append(_en_moins_de_mille(n))
    return " ".join(morceaux)


# --- Arabe ------------------------------------------------------------------------------------
# Forme d'usage dans les rapports algériens : « مليون وتسعمائة ألف دينار جزائري ».

AR_UNITES = ["صفر", "واحد", "اثنان", "ثلاثة", "أربعة", "خمسة", "ستة", "سبعة", "ثمانية", "تسعة", "عشرة",
             "أحد عشر", "اثنا عشر", "ثلاثة عشر", "أربعة عشر", "خمسة عشر", "ستة عشر", "سبعة عشر", "ثمانية عشر", "تسعة عشر"]
AR_DIZAINES = ["", "", "عشرون", "ثلاثون", "أربعون", "خمسون", "ستون", "سبعون", "ثمانون", "تسعون"]
AR_CENTAINES = ["", "مائة", "مائتان", "ثلاثمائة", "أربعمائة", "خمسمائة", "ستمائة", "سبعمائة", "ثمانمائة", "تسعمائة"]
# (singulier, duel, pluriel de 3 à 10, au-delà de 10)
AR_ECHELLES = [
    (10**9, ("مليار", "ملياران", "مليارات", "مليار")),
    (10**6, ("مليون", "مليونان", "ملايين", "مليون")),
    (10**3, ("ألف", "ألفان", "آلاف", "ألف")),
]


def _ar_moins_de_mille(n, annexion=False):
    c, r = divmod(n, 100)
    morceaux = []
    if c:
        # « مائتا ألف » : le duel perd son ن devant le mot qu'il quantifie.
        morceaux.append("مائتا" if c == 2 and not r and annexion else AR_CENTAINES[c])
    if r:
        if r < 20:
            morceaux.append(AR_UNITES[r])
        else:
            d, u = divmod(r, 10)
            morceaux.append(f"{AR_UNITES[u]} و{AR_DIZAINES[d]}" if u else AR_DIZAINES[d])
    return " و".join(morceaux)


def entier_en_arabe(n):
    n = int(n)
    if n < 0:
        return "ناقص " + entier_en_arabe(-n)
    if n == 0:
        return "صفر"
    morceaux = []
    for valeur, (un, deux, pluriel, grand) in AR_ECHELLES:
        q, n = divmod(n, valeur)
        if q == 1:
            morceaux.append(un)
        elif q == 2:
            morceaux.append(deux)
        elif 3 <= q <= 10:
            morceaux.append(f"{_ar_moins_de_mille(q)} {pluriel}")
        elif q:
            morceaux.append(f"{_ar_moins_de_mille(q, annexion=True)} {grand}")
    if n:
        morceaux.append(_ar_moins_de_mille(n))
    return " و".join(morceaux)


def montant_en_lettres_langue(montant, langue="fr"):
    if langue == "fr":
        return montant_en_lettres(montant)
    montant = Decimal(montant).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    negatif = montant < 0
    montant = abs(montant)
    dinars = int(montant)
    centimes = int((montant - dinars) * 100)
    if langue == "en":
        texte = f"{entier_en_anglais(dinars)} Algerian dinar{'s' if dinars != 1 else ''}"
        if centimes:
            texte += f" and {entier_en_anglais(centimes)} centime{'s' if centimes != 1 else ''}"
        return ("minus " if negatif else "") + texte
    texte = f"{entier_en_arabe(dinars)} دينار جزائري"
    if centimes:
        texte += f" و{entier_en_arabe(centimes)} سنتيم"
    return ("ناقص " if negatif else "") + texte
