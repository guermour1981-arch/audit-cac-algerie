"""Export des rapports en Word (.docx, python-docx) et en PDF (conversion par LibreOffice)."""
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

from .redaction import date_longue, sections, titre_rapport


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


def docx(rapport, cabinet):
    m, e = rapport.mission, rapport.mission.entite
    doc = Document()
    for s in doc.sections:
        s.top_margin = s.bottom_margin = Cm(2.2)
        s.left_margin = s.right_margin = Cm(2.3)
    style = doc.styles["Normal"]
    style.font.name = "Times New Roman"
    style.font.size = Pt(11.5)
    style.paragraph_format.space_after = Pt(6)

    section = doc.sections[0]
    entete = section.header.paragraphs[0]
    entete.text = f"{cabinet.nom} – Commissaire aux comptes" + (f" – Agrément n° {cabinet.numero_agrement}" if cabinet.numero_agrement else "")
    entete.alignment = WD_ALIGN_PARAGRAPH.CENTER
    pied = section.footer.paragraphs[0]
    pied.text = " – ".join(x for x in [cabinet.adresse.replace("\n", ", "), cabinet.telephone, cabinet.email] if x) + "    Page "
    pied.alignment = WD_ALIGN_PARAGRAPH.CENTER
    _numero_de_page(pied)

    titre, sous_titre = titre_rapport(rapport)
    t = doc.add_heading(titre, level=0)
    t.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p = doc.add_paragraph(sous_titre)
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.runs[0].italic = True

    ident = doc.add_paragraph()
    ident.add_run(e.raison_sociale).bold = True
    details = [e.get_forme_juridique_display()]
    if e.capital_social:
        from .redaction import fmt

        details.append(f"au capital de {fmt(e.capital_social)} DA")
    if e.adresse:
        details.append(e.adresse.replace("\n", ", "))
    if e.registre_commerce:
        details.append(f"RC {e.registre_commerce}")
    if e.nif:
        details.append(f"NIF {e.nif}")
    ident.add_run("\n" + " – ".join(details))

    dest = rapport.destinataire or ""
    if dest:
        doc.add_paragraph(dest).runs[0].bold = True
    for s in sections(rapport):
        if s.niveau == 1:
            doc.add_heading(s.titre, level=1)
            continue
        doc.add_heading(s.titre, level=2)
        for bloc in s.texte.split("\n\n"):
            lignes = [x for x in bloc.split("\n") if x.strip()]
            for i, ligne in enumerate(lignes):
                # Une ligne par paragraphe : évite l'étirement des lignes justifiées avant un saut de ligne.
                par = doc.add_paragraph()
                par.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
                if i < len(lignes) - 1:
                    par.paragraph_format.space_after = Pt(1)
                run = par.add_run(ligne)
                if i == 0 and len(lignes) > 1 and s.code in TITRES_EN_GRAS:
                    run.bold = True

    doc.add_paragraph()
    lieu = rapport.lieu or ""
    date = date_longue(rapport.date_rapport) if rapport.date_rapport else "[date]"
    fin = doc.add_paragraph(f"Fait à {lieu}, le {date}" if lieu else f"Le {date}")
    fin.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    sig = doc.add_paragraph()
    sig.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    sig.add_run("Le commissaire aux comptes\n").bold = True
    sig.add_run(cabinet.nom)
    if cabinet.numero_agrement:
        sig.add_run(f"\nAgrément n° {cabinet.numero_agrement}")
    if cabinet.numero_inscription:
        sig.add_run(f"\nInscription au tableau de la Chambre nationale n° {cabinet.numero_inscription}")
    if cabinet.adresse:
        sig.add_run("\n" + cabinet.adresse.replace("\n", ", "))
    images = doc.add_paragraph()
    images.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    run = images.add_run()
    _image(run, cabinet.signature, Cm(4))
    run.add_text("  ")
    _image(run, cabinet.cachet, Cm(3.5))

    if rapport.type == "general":
        doc.add_heading("Annexe", level=1)
        doc.add_paragraph(f"États financiers de l'exercice clos le {date_longue(m.exercice_fin)} (bilan, compte de résultat, "
                          "tableau des flux de trésorerie, tableau de variation des capitaux propres et annexe), paraphés par le "
                          "commissaire aux comptes.")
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
