"""Lecture de la liasse fiscale (PDF) : postes clés du bilan et du compte de résultat.

- PDF numérique : le texte est lu directement (pdfplumber).
- PDF scanné : chaque page est passée en OCR (Tesseract, français + arabe) si
  pytesseract et Tesseract sont installés ; sinon les postes sont à saisir à la main.

Les montants lus par OCR, ou dont la colonne est ambiguë, sont marqués « à confirmer ».
"""
import re
from dataclasses import dataclass
from decimal import Decimal

from django.conf import settings

from .lecture import ErreurLecture, montant, normaliser

# Postes recherchés : code interne → (libellé affiché, motifs dans le texte normalisé).
POSTES = {
    "TOTAL_ACTIF": ("Total général actif", [r"total general (de l )?actif", r"total actif"]),
    "TOTAL_PASSIF": ("Total général passif", [r"total general (du )?passif", r"total passif"]),
    "CAPITAUX_PROPRES": ("Total capitaux propres", [r"total\b.{0,8}capitaux propres", r"capitaux propres total"]),
    "CAPITAL": ("Capital émis", [r"capital emis", r"capital social"]),
    "CHIFFRE_AFFAIRES": ("Chiffre d'affaires", [r"chiffre d affaires", r"ventes et produits annexes"]),
    "RESULTAT_NET": ("Résultat net de l'exercice", [r"resultat net de l exercice", r"resultat net"]),
}

RE_NOMBRE = re.compile(r"\(?-?\d{1,3}(?:[   .]\d{3})+(?:,\d{1,2})?\)?|\(?-?\d+(?:,\d{1,2})?\)?")
MIN_CARACTERES_TEXTE = 80  # en dessous, la page est considérée comme scannée


@dataclass
class ValeurLue:
    poste: str
    libelle: str
    montant: Decimal
    montant_n1: Decimal | None
    page: int
    methode: str
    confiance: float


def _nombres(ligne):
    resultats = []
    for brut in RE_NOMBRE.findall(ligne):
        chiffres = re.sub(r"\D", "", brut)
        if len(chiffres) < 2:
            continue  # numéro de note, de ligne…
        try:
            resultats.append(montant(brut))
        except ErreurLecture:
            continue
    return resultats


def _interpreter(nombres):
    """Choisit (N, N-1, confiance) selon le nombre de colonnes lues sur la ligne."""
    if len(nombres) >= 4:  # brut, amortissements, net N, net N-1
        return nombres[2], nombres[3], 0.85
    if len(nombres) == 3:  # brut, amortissements, net — ou net N, N-1 et une note
        return nombres[2], None, 0.6
    if len(nombres) == 2:  # N, N-1
        return nombres[0], nombres[1], 0.95
    if len(nombres) == 1:
        return nombres[0], None, 0.8
    return None, None, 0.0


def chercher_postes(textes_par_page, methode):
    """textes_par_page : liste de (numéro de page, texte). Retourne {poste: ValeurLue}."""
    trouves = {}
    for page, texte in textes_par_page:
        for ligne in texte.splitlines():
            norm = normaliser(ligne).replace("'", " ").replace("’", " ")
            for code, (libelle, motifs) in POSTES.items():
                if code in trouves:
                    continue
                if any(re.search(m, norm) for m in motifs):
                    n, n1, confiance = _interpreter(_nombres(ligne))
                    if n is None:
                        continue
                    if methode == "ocr":
                        confiance = min(confiance, 0.7)
                    trouves[code] = ValeurLue(code, ligne.strip()[:255], n, n1, page, methode, confiance)
    return trouves


def _ocr_page(page):
    try:
        import pytesseract
    except ImportError as exc:
        raise ErreurLecture(
            "Cette liasse est scannée et l'OCR n'est pas installé sur le serveur "
            "(pytesseract + Tesseract). Saisissez les postes à la main."
        ) from exc
    image = page.to_image(resolution=300).original
    return pytesseract.image_to_string(image, lang=settings.OCR_LANGUES, config="--psm 6")


def lire_liasse(chemin):
    """Retourne (valeurs trouvées, méthode utilisée, nombre de pages)."""
    import pdfplumber

    textes, methode = [], "texte"
    with pdfplumber.open(chemin) as pdf:
        nb_pages = len(pdf.pages)
        for numero, page in enumerate(pdf.pages, start=1):
            texte = page.extract_text() or ""
            if len(texte.strip()) < MIN_CARACTERES_TEXTE:
                texte = _ocr_page(page)
                methode = "ocr"
            textes.append((numero, texte))
    return chercher_postes(textes, methode), methode, nb_pages
