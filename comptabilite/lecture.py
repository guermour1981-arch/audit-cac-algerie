"""Lecture des fichiers Excel / CSV de balance et de grand livre.

Les exports varient d'un logiciel comptable à l'autre. Ce module :
- lit le fichier en lignes de cellules brutes ;
- repère la ligne d'en-tête et propose une correspondance des colonnes ;
- convertit les montants écrits à l'algérienne (« 1 234 567,89 », « (1 234,00) »…).
"""
import csv
import datetime as dt
import io
import re
import unicodedata
from decimal import Decimal, InvalidOperation
from pathlib import Path

ZERO = Decimal("0")

CHAMPS_BALANCE = [
    "compte", "libelle",
    "ouverture_debit", "ouverture_credit",
    "mouvement_debit", "mouvement_credit",
    "cloture_debit", "cloture_credit",
    "ouverture_solde", "cloture_solde",
]
CHAMPS_OBLIGATOIRES_BALANCE = ["compte"]
CHAMPS_GRAND_LIVRE = ["date", "journal", "piece", "compte", "libelle", "debit", "credit", "solde"]

RE_COMPTE = re.compile(r"^\d{2,}[0-9A-Za-z]*$")


class ErreurLecture(Exception):
    pass


# --- Normalisation -------------------------------------------------------------------------

def normaliser(texte):
    """Minuscules, sans accents, espaces simplifiés."""
    if texte is None:
        return ""
    texte = str(texte).replace("\n", " ").replace("°", " ").replace(".", " ")
    texte = unicodedata.normalize("NFKD", texte)
    texte = "".join(c for c in texte if not unicodedata.combining(c))
    return re.sub(r"\s+", " ", texte).strip().lower()


def montant(valeur):
    """Convertit une cellule en Decimal. Cellule vide → 0.

    Gère : nombres Excel, « 1 234 567,89 », « 1.234.567,89 », « 1,234,567.89 »,
    négatifs « -12 », « (12) », « 12- », suffixes « DA » / « DZD ».
    """
    if valeur is None:
        return ZERO
    if isinstance(valeur, bool):
        raise ErreurLecture(f"Montant illisible : {valeur!r}")
    if isinstance(valeur, (int, float, Decimal)):
        return Decimal(str(valeur)).quantize(Decimal("0.01"))
    texte = str(valeur).strip()
    if texte in {"", "-", "—"}:
        return ZERO
    negatif = False
    if texte.startswith("(") and texte.endswith(")"):
        negatif, texte = True, texte[1:-1]
    if texte.endswith("-"):
        negatif, texte = True, texte[:-1]
    if texte.startswith("-"):
        negatif, texte = True, texte[1:]
    texte = re.sub(r"(?i)\s*(da|dzd|dinars?)\s*$", "", texte)
    texte = texte.replace(" ", " ").replace(" ", " ").replace("'", "").replace(" ", "")
    if "," in texte and "." in texte:
        if texte.rfind(",") > texte.rfind("."):
            texte = texte.replace(".", "").replace(",", ".")
        else:
            texte = texte.replace(",", "")
    elif "," in texte:
        partie_dec = texte.split(",")[-1]
        if texte.count(",") == 1 and len(partie_dec) != 3:
            texte = texte.replace(",", ".")
        else:
            texte = texte.replace(",", "")
    elif texte.count(".") > 1:
        texte = texte.replace(".", "")
    try:
        resultat = Decimal(texte)
    except InvalidOperation as exc:
        raise ErreurLecture(f"Montant illisible : {valeur!r}") from exc
    if negatif:
        resultat = -resultat
    return resultat.quantize(Decimal("0.01"))


def date_cellule(valeur):
    if valeur is None or valeur == "":
        return None
    if isinstance(valeur, dt.datetime):
        return valeur.date()
    if isinstance(valeur, dt.date):
        return valeur
    if isinstance(valeur, (int, float)):
        # Numéro de série Excel.
        return (dt.datetime(1899, 12, 30) + dt.timedelta(days=float(valeur))).date()
    texte = str(valeur).strip()
    for fmt in ("%d/%m/%Y", "%d-%m-%Y", "%d.%m.%Y", "%Y-%m-%d", "%d/%m/%y", "%Y-%m-%d %H:%M:%S"):
        try:
            return dt.datetime.strptime(texte, fmt).date()
        except ValueError:
            continue
    raise ErreurLecture(f"Date illisible : {valeur!r}")


def texte_compte(valeur):
    """Numéro de compte en texte, sans « .0 » ajouté par Excel."""
    if valeur is None:
        return ""
    if isinstance(valeur, float) and valeur.is_integer():
        valeur = int(valeur)
    return str(valeur).strip().replace(" ", "")


# --- Lecture brute --------------------------------------------------------------------------

def lire_lignes(chemin, nom=None):
    """Retourne la liste des lignes (listes de cellules) de la première feuille utile."""
    suffixe = Path(nom or str(chemin)).suffix.lower()
    if suffixe in {".xlsx", ".xlsm"}:
        import openpyxl

        classeur = openpyxl.load_workbook(chemin, read_only=True, data_only=True)
        feuille = max(classeur.worksheets, key=lambda f: f.max_row or 0)
        lignes = [list(l) for l in feuille.iter_rows(values_only=True)]
        classeur.close()
        return lignes
    if suffixe == ".xls":
        import pandas as pd

        try:
            df = pd.read_excel(chemin, header=None, dtype=object)
        except ImportError as exc:  # xlrd absent
            raise ErreurLecture("Format .xls : enregistrez le fichier en .xlsx ou installez xlrd.") from exc
        return [[None if pd.isna(c) else c for c in ligne] for ligne in df.itertuples(index=False)]
    if suffixe in {".csv", ".txt"}:
        brut = Path(chemin).read_bytes()
        for encodage in ("utf-8-sig", "cp1252", "latin-1"):
            try:
                contenu = brut.decode(encodage)
                break
            except UnicodeDecodeError:
                continue
        try:
            dialecte = csv.Sniffer().sniff(contenu[:5000], delimiters=";,\t|")
        except csv.Error:
            dialecte = csv.excel
            dialecte.delimiter = ";"
        return [[c if c != "" else None for c in ligne] for ligne in csv.reader(io.StringIO(contenu), dialecte)]
    raise ErreurLecture(f"Format non pris en charge : {suffixe or 'inconnu'}. Utilisez .xlsx, .xls ou .csv.")


# --- Détection de la ligne d'en-tête et des colonnes ------------------------------------------

MOTS_OUVERTURE = ("initial", "ouverture", "anterieur", "a nouveau", "an ", "report", "debut", "precedent")
MOTS_MOUVEMENT = ("mouvement", "periode", "mvt", "de l exercice", "cumul")
MOTS_CLOTURE = ("final", "cloture", "fin ", "fin d", "solde")


def _periode(libelle):
    if any(m in libelle for m in MOTS_OUVERTURE):
        return "ouverture"
    if any(m in libelle for m in MOTS_MOUVEMENT):
        return "mouvement"
    if any(m in libelle for m in MOTS_CLOTURE):
        return "cloture"
    return None


def _libelles_combines(lignes, index):
    """Libellés de la ligne d'en-tête, préfixés par la ligne au-dessus (en-têtes sur deux niveaux)."""
    entete = lignes[index]
    dessus = lignes[index - 1] if index > 0 else []
    combines, precedent = [], ""
    for i, cellule in enumerate(entete):
        haut = dessus[i] if i < len(dessus) else None
        if haut not in (None, ""):
            precedent = normaliser(haut)
        elif i > 0 and (entete[i - 1] in (None, "")):
            precedent = ""
        bas = normaliser(cellule)
        combines.append(f"{precedent} {bas}".strip() if precedent and precedent != bas else bas)
    return combines


def correspondance_balance(libelles):
    corr, debits, credits = {}, [], []
    for i, lib in enumerate(libelles):
        if not lib:
            continue
        est_debit = "debit" in lib or lib.endswith(" d") or lib == "d"
        est_credit = "credit" in lib or lib.endswith(" c") or lib == "c"
        if "libelle" in lib or lib == "nom" or "intitule" in lib or "designation" in lib:
            corr.setdefault("libelle", i)
        elif ("compte" in lib or lib in {"cpte", "cpt", "n", "numero", "code"}) and not (est_debit or est_credit):
            corr.setdefault("compte", i)
        elif est_debit or est_credit:
            periode = _periode(lib)
            (debits if est_debit else credits).append((i, periode))
        elif "solde" in lib:
            periode = _periode(lib.replace("solde", "")) or "cloture"
            corr.setdefault(f"{periode}_solde", i)
    for colonnes, sens in ((debits, "debit"), (credits, "credit")):
        sans_periode = [i for i, p in colonnes if p is None]
        for i, p in colonnes:
            if p:
                corr.setdefault(f"{p}_{sens}", i)
        libres = [p for p in ("ouverture", "mouvement", "cloture") if f"{p}_{sens}" not in corr]
        if len(sans_periode) == 1:
            libres = ["cloture"] if "cloture" in libres else libres
        elif len(sans_periode) == 2 and len(libres) == 3:
            libres = ["mouvement", "cloture"]
        for i, p in zip(sans_periode, libres):
            corr[f"{p}_{sens}"] = i
    return corr


def correspondance_grand_livre(libelles):
    corr = {}
    for i, lib in enumerate(libelles):
        if not lib:
            continue
        if lib.startswith("date") or lib == "dt":
            corr.setdefault("date", i)
        elif "journal" in lib or lib in {"jnl", "jl", "code jnl"}:
            corr.setdefault("journal", i)
        elif "piece" in lib or "ref" in lib or lib in {"n piece", "document", "num"}:
            corr.setdefault("piece", i)
        elif "libelle" in lib or lib == "nom" or "intitule" in lib or "designation" in lib:
            corr.setdefault("libelle", i)
        elif "debit" in lib:
            corr.setdefault("debit", i)
        elif "credit" in lib:
            corr.setdefault("credit", i)
        elif "solde" in lib:
            corr.setdefault("solde", i)
        elif "compte" in lib or lib in {"cpte", "cpt"}:
            corr.setdefault("compte", i)
    return corr


def detecter_entete(lignes, type_fichier, max_lignes=40):
    """Retourne (index de la ligne d'en-tête, correspondance) avec le meilleur score."""
    fonction = correspondance_balance if type_fichier == "balance" else correspondance_grand_livre
    meilleur = (None, {}, 0)
    for index in range(min(len(lignes), max_lignes)):
        if sum(1 for c in lignes[index] if c not in (None, "")) < 2:
            continue
        corr = fonction(_libelles_combines(lignes, index))
        score = len(corr) + (3 if "debit" in "".join(corr) else 0)
        if score > meilleur[2]:
            meilleur = (index, corr, score)
    if meilleur[0] is None:
        raise ErreurLecture("Aucune ligne d'en-tête reconnue. Indiquez les colonnes manuellement.")
    return meilleur[0], meilleur[1]


def libelles_entete(lignes, index):
    return [str(c) if c is not None else "" for c in lignes[index]]


# --- Extraction ------------------------------------------------------------------------------

def _cellule(ligne, corr, champ):
    i = corr.get(champ)
    if i is None or i >= len(ligne):
        return None
    return ligne[i]


def extraire_balance(lignes, index_entete, corr):
    """Retourne une liste de dicts (une par compte). Les lignes de total sont ignorées."""
    if "compte" not in corr:
        raise ErreurLecture("La colonne « compte » est obligatoire.")
    if not any(k.endswith(("_debit", "_credit", "_solde")) for k in corr):
        raise ErreurLecture("Aucune colonne de montant reconnue (débit, crédit ou solde).")
    resultat = []
    for numero, ligne in enumerate(lignes[index_entete + 1:], start=index_entete + 2):
        compte = texte_compte(_cellule(ligne, corr, "compte"))
        if not compte or not RE_COMPTE.match(compte):
            continue  # ligne vide, total, sous-total ou titre de classe
        donnees = {"ligne_source": numero, "compte": compte, "libelle": str(_cellule(ligne, corr, "libelle") or "")[:255]}
        for periode in ("ouverture", "mouvement", "cloture"):
            debit = montant(_cellule(ligne, corr, f"{periode}_debit"))
            credit = montant(_cellule(ligne, corr, f"{periode}_credit"))
            if f"{periode}_solde" in corr and f"{periode}_debit" not in corr:
                solde = montant(_cellule(ligne, corr, f"{periode}_solde"))
                debit, credit = (solde, ZERO) if solde >= 0 else (ZERO, -solde)
            donnees[f"{periode}_debit"] = debit
            donnees[f"{periode}_credit"] = credit
        if "cloture_debit" not in corr and "cloture_solde" not in corr:
            # Solde de clôture recalculé : ouverture + mouvements.
            solde = (donnees["ouverture_debit"] - donnees["ouverture_credit"]
                     + donnees["mouvement_debit"] - donnees["mouvement_credit"])
            donnees["cloture_debit"], donnees["cloture_credit"] = (solde, ZERO) if solde >= 0 else (ZERO, -solde)
        resultat.append(donnees)
    if not resultat:
        raise ErreurLecture("Aucun compte lu : vérifiez la colonne « compte ».")
    return resultat


def extraire_grand_livre(lignes, index_entete, corr):
    """Retourne une liste de dicts (une par écriture).

    Si le fichier n'a pas de colonne « compte », le compte est lu sur les lignes de titre
    du type « 401000 Fournisseurs » ou « Compte : 401000 ».
    """
    if "debit" not in corr or "credit" not in corr:
        raise ErreurLecture("Les colonnes « débit » et « crédit » sont obligatoires.")
    resultat, compte_courant = [], ""
    for numero, ligne in enumerate(lignes[index_entete + 1:], start=index_entete + 2):
        cellules = [c for c in ligne if c not in (None, "")]
        if not cellules:
            continue
        compte = texte_compte(_cellule(ligne, corr, "compte")) if "compte" in corr else ""
        debit = montant(_cellule(ligne, corr, "debit"))
        credit = montant(_cellule(ligne, corr, "credit"))
        if "compte" not in corr and debit == 0 and credit == 0:
            titre = normaliser(cellules[0]).replace("compte", "").replace(":", "").strip()
            premier = titre.split(" ")[0] if titre else ""
            if RE_COMPTE.match(premier):
                compte_courant = premier
            continue
        if debit == 0 and credit == 0:
            continue
        libelle_norm = normaliser(_cellule(ligne, corr, "libelle"))
        if libelle_norm.startswith(("total", "solde", "report", "cumul")):
            continue
        compte = compte or compte_courant
        if not compte:
            raise ErreurLecture(f"Ligne {numero} : compte introuvable.")
        try:
            date = date_cellule(_cellule(ligne, corr, "date"))
        except ErreurLecture:
            date = None
        resultat.append({
            "ligne_source": numero,
            "date": date,
            "journal": str(_cellule(ligne, corr, "journal") or "")[:30],
            "piece": str(_cellule(ligne, corr, "piece") or "")[:60],
            "compte": compte,
            "libelle": str(_cellule(ligne, corr, "libelle") or "")[:255],
            "debit": debit,
            "credit": credit,
        })
    if not resultat:
        raise ErreurLecture("Aucune écriture lue.")
    return resultat
