"""Export des rapports en Word (.docx, python-docx) et en PDF (conversion par LibreOffice)."""
import re
import shutil
import subprocess
import tempfile
from io import BytesIO
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt

from . import documents
from .langues import langue as get_langue
from .redaction import destinataire, sections, titre_rapport


TITRES_EN_GRAS = {"observations", "questions_cles", "autres_points"}


class ConversionImpossible(Exception):
    pass


def _numero_de_page(paragraphe):
    run = paragraphe.add_run()
    for tag, texte in (("begin", None), (None, "PAGE"), ("end", None)):
        if tag:
            el = OxmlElement("w:fldChar")
            el.set(qn("w:fldCharType"), tag)
        else:
            el = OxmlElement("w:instrText")
            el.set(qn("xml:space"), "preserve")
            el.text = texte
        run._r.append(el)


def _image(run, champ, largeur):
    if champ:
        try:
            run.add_picture(champ.path, width=largeur)
            return True
        except (OSError, ValueError, NotImplementedError):
            return False
    return False


POLICE_ARABE = "Noto Naskh Arabic"  # installée dans l'image Docker (fonts-noto-core) ; Word la remplace si absente


def _rtl_paragraphe(par):
    """Paragraphe de droite à gauche : sens du paragraphe et des segments, police arabe."""
    ppr = par._p.get_or_add_pPr()
    if ppr.find(qn("w:bidi")) is None:
        ppr.insert(0, OxmlElement("w:bidi"))
    for run in par.runs:
        _rtl_run(run)


CHIFFRES_ESPACES = re.compile(r"(?<=\d) (?=\d{3}(?!\d))")
MONTANT_SAISI = re.compile(r"(?<![\d\u2066])(\d{1,3}(?:[ \u00a0]\d{3})+(?:,\d+)?)(?![\d\u2069])")


def _rtl_run(run):
    # Montants saisis avec des espaces (« 250 000 ») : espaces insécables, sinon les groupes s'inversent en arabe.
    if run.text and MONTANT_SAISI.search(run.text):
        run.text = MONTANT_SAISI.sub(lambda m: "\u2066" + m.group(1).replace(" ", "\u202f").replace("\u00a0", "\u202f") + "\u2069", run.text)
    rpr = run._r.get_or_add_rPr()
    fonts = rpr.find(qn("w:rFonts"))
    if fonts is None:
        fonts = OxmlElement("w:rFonts")
        rpr.insert(0, fonts)
    fonts.set(qn("w:cs"), POLICE_ARABE)
    if rpr.find(qn("w:rtl")) is None:
        rpr.append(OxmlElement("w:rtl"))


def _identification(par, e, L):
    T = L.T
    par.add_run(e.raison_sociale).bold = True
    details = [L.FORMES.get(e.forme_juridique, "")]
    if e.capital_social:
        details.append(T["capital"].format(montant=L.fmt(e.capital_social)))
    if e.adresse:
        details.append(e.adresse.replace("\n", ", "))
    if e.registre_commerce:
        details.append(T["rc"].format(numero=e.registre_commerce))
    if e.nif:
        details.append(T["nif"].format(numero=e.nif))
    par.add_run("\n" + " – ".join(d for d in details if d))


def docx(rapport, cabinet, code="fr"):
    L = get_langue(code)
    T = L.T
    m, e = rapport.mission, rapport.mission.entite
    doc = Document()
    for s in doc.sections:
        s.top_margin = s.bottom_margin = Cm(2.2)
        s.left_margin = s.right_margin = Cm(2.3)
    style = doc.styles["Normal"]
    style.font.name = "Times New Roman"
    style.font.size = Pt(13 if L.RTL else 11.5)
    style.paragraph_format.space_after = Pt(6)
    if L.RTL:
        rpr = style.element.get_or_add_rPr()
        fonts = rpr.find(qn("w:rFonts"))
        if fonts is None:
            fonts = OxmlElement("w:rFonts")
            rpr.insert(0, fonts)
        fonts.set(qn("w:cs"), POLICE_ARABE)
        taille = OxmlElement("w:szCs")
        taille.set(qn("w:val"), "26")
        rpr.append(taille)
        lang = OxmlElement("w:lang")
        lang.set(qn("w:bidi"), "ar-DZ")
        rpr.append(lang)

    # Début et fin de ligne : en arabe, « droite » devient le début du paragraphe.
    DEBUT = WD_ALIGN_PARAGRAPH.RIGHT if L.RTL else WD_ALIGN_PARAGRAPH.LEFT
    FIN = WD_ALIGN_PARAGRAPH.LEFT if L.RTL else WD_ALIGN_PARAGRAPH.RIGHT
    paragraphes = []

    def ajouter(texte="", aligne=None, gras=False, italique=False):
        par = doc.add_paragraph()
        if texte:
            run = par.add_run(texte)
            run.bold, run.italic = gras, italique
        if aligne is not None:
            par.alignment = aligne
        paragraphes.append(par)
        return par

    def titre(texte, niveau):
        h = doc.add_heading(texte, level=niveau)
        if niveau == 0:
            h.alignment = WD_ALIGN_PARAGRAPH.CENTER
        elif L.RTL:
            h.alignment = DEBUT
        paragraphes.append(h)
        return h

    affirmation = rapport.type == "affirmation"  # lettre de la direction : papier à en-tête de l'entité
    section = doc.sections[0]
    entete = section.header.paragraphs[0]
    if affirmation:
        entete.text = e.raison_sociale
        coordonnees = [e.adresse.replace("\n", ", ")]
    else:
        entete.text = T["entete"].format(nom=cabinet.nom) + (
            " – " + T["agrement"].format(numero=cabinet.numero_agrement) if cabinet.numero_agrement else "")
        coordonnees = [cabinet.adresse.replace("\n", ", "), cabinet.telephone, cabinet.email]
    entete.alignment = WD_ALIGN_PARAGRAPH.CENTER
    pied = section.footer.paragraphs[0]
    pied.text = " – ".join(x for x in coordonnees if x) + f"    {T['page']} "
    pied.alignment = WD_ALIGN_PARAGRAPH.CENTER
    _numero_de_page(pied)
    paragraphes += [entete, pied]

    titre_principal, sous_titre = titre_rapport(rapport, L)
    titre(titre_principal, 0)
    ajouter(sous_titre, WD_ALIGN_PARAGRAPH.CENTER, italique=True)

    ident = ajouter(aligne=DEBUT if L.RTL else None) if not affirmation else None
    if ident is not None:
        _identification(ident, e, L)

    dest = destinataire(rapport, L)
    if dest:
        ajouter(dest, DEBUT if L.RTL else None, gras=True)
    for s in sections(rapport, code):
        if s.niveau == 1:
            titre(s.titre, 1)
            continue
        titre(s.titre, 2)
        for bloc in s.texte.split("\n\n"):
            lignes = [x for x in bloc.split("\n") if x.strip()]
            for i, ligne in enumerate(lignes):
                # Une ligne par paragraphe : évite l'étirement des lignes justifiées avant un saut de ligne.
                par = ajouter(ligne, WD_ALIGN_PARAGRAPH.JUSTIFY, gras=i == 0 and len(lignes) > 1 and s.code in TITRES_EN_GRAS)
                if i < len(lignes) - 1:
                    par.paragraph_format.space_after = Pt(1)

    ajouter()
    date = L.date_longue(rapport.date_rapport) if rapport.date_rapport else "[date]"
    ajouter(T["fait_a"].format(lieu=rapport.lieu, date=date) if rapport.lieu else T["le"].format(date=date), FIN)
    if affirmation:
        sig = ajouter(aligne=FIN)
        sig.add_run(f"Pour {e.raison_sociale}").bold = True
        for nom in documents.signataires(rapport):
            ajouter(nom, FIN).paragraph_format.space_before = Pt(36)
    else:
        sig = ajouter(aligne=FIN)
        sig.add_run(T["signataire"] + "\n").bold = True
        sig.add_run(cabinet.nom)
        if cabinet.numero_agrement:
            sig.add_run("\n" + T["agrement"].format(numero=cabinet.numero_agrement))
        if cabinet.numero_inscription:
            sig.add_run("\n" + T["inscription"].format(numero=cabinet.numero_inscription))
        if cabinet.adresse:
            sig.add_run("\n" + cabinet.adresse.replace("\n", ", "))
        images = ajouter(aligne=FIN)
        run = images.add_run()
        _image(run, cabinet.signature, Cm(4))
        run.add_text("  ")
        _image(run, cabinet.cachet, Cm(3.5))

    if rapport.type == "mission":
        ajouter()
        accord = ajouter()
        accord.add_run("Lu et approuvé, bon pour accord").bold = True
        accord.add_run(f"\nPour {e.raison_sociale}")
        for nom in documents.signataires(rapport):
            accord.add_run(f"\n{nom}")
        ajouter("Date : ............................          Signature et cachet :").paragraph_format.space_before = Pt(12)

    if rapport.type == "general":
        titre(T["annexe"], 1)
        ajouter(T["annexe_texte"].format(fin=L.date_longue(m.exercice_fin)), WD_ALIGN_PARAGRAPH.JUSTIFY)
    if L.RTL:
        for par in paragraphes:
            _rtl_paragraphe(par)
    tampon = BytesIO()
    doc.save(tampon)
    return tampon.getvalue()


def soffice():
    return shutil.which("soffice") or shutil.which("libreoffice")


def pdf(contenu_docx):
    executable = soffice()
    if not executable:
        raise ConversionImpossible("LibreOffice n'est pas installé : la conversion en PDF est impossible sur ce poste. "
                                   "Téléchargez le Word, ou lancez l'application avec Docker.")
    with tempfile.TemporaryDirectory() as dossier:
        source = Path(dossier) / "rapport.docx"
        source.write_bytes(contenu_docx)
        try:
            subprocess.run(
                [executable, f"-env:UserInstallation=file://{dossier}/profil", "--headless", "--convert-to", "pdf",
                 "--outdir", dossier, str(source)],
                check=True, capture_output=True, timeout=120,
            )
        except (subprocess.SubprocessError, OSError) as exc:
            raise ConversionImpossible(f"La conversion en PDF a échoué : {exc}") from exc
        cible = Path(dossier) / "rapport.pdf"
        if not cible.exists():
            raise ConversionImpossible("La conversion en PDF n'a produit aucun fichier.")
        return cible.read_bytes()
