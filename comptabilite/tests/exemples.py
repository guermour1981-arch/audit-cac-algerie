"""Fichiers exemples fictifs (SPA « Exemple ») pour les tests et la démonstration.

Balance équilibrée, grand livre cohérent avec la balance, liasse concordante.
Résultat : perte de 150 000 DA ; total du bilan : 1 900 000 DA.
"""
import datetime as dt
from decimal import Decimal
from pathlib import Path

D = Decimal

# compte, libellé, solde d'ouverture signé, solde de clôture signé (positif = débiteur)
COMPTES = [
    ("101000", "Capital émis", D("-1000000"), D("-1000000")),
    ("106000", "Réserves", D("-200000"), D("-200000")),
    ("164000", "Emprunts auprès des établissements de crédit", D("-500000"), D("-500000")),
    ("215000", "Installations techniques", D("1200000"), D("1200000")),
    ("281500", "Amortissements des installations", D("-200000"), D("-300000")),
    ("310000", "Matières premières", D("0"), D("250000")),
    ("411000", "Clients", D("0"), D("400000")),
    ("401000", "Fournisseurs", D("0"), D("-350000")),
    ("512000", "Banque BEA", D("700000"), D("300000")),
    ("530000", "Caisse", D("0"), D("50000")),
    ("600000", "Achats consommés", D("0"), D("900000")),
    ("620000", "Services extérieurs", D("0"), D("750000")),
    ("630000", "Charges de personnel", D("0"), D("300000")),
    ("681000", "Dotations aux amortissements", D("0"), D("100000")),
    ("700000", "Ventes de marchandises", D("0"), D("-1900000")),
]


def _dc(solde):
    return (solde, D("0")) if solde >= 0 else (D("0"), -solde)


def lignes_balance(comptes=COMPTES):
    for compte, libelle, ouv, clo in comptes:
        mvt = clo - ouv
        yield compte, libelle, *_dc(ouv), *_dc(mvt), *_dc(clo)


def ecrire_balance_xlsx(chemin, comptes=COMPTES):
    import openpyxl

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Balance"
    ws.append(["SPA EXEMPLE"])
    ws.append(["Balance générale au 31/12/2025"])
    ws.append([])
    ws.append(["", "", "Solde initial", "", "Mouvements", "", "Solde final", ""])
    ws.append(["N° Compte", "Intitulé", "Débit", "Crédit", "Débit", "Crédit", "Débit", "Crédit"])
    classe = None
    for ligne in lignes_balance(comptes):
        if classe and ligne[0][0] != classe:
            ws.append([f"Total classe {classe}"])
        classe = ligne[0][0]
        ws.append([int(ligne[0]), ligne[1], *[float(x) for x in ligne[2:]]])
    ws.append(["TOTAL GENERAL"])
    wb.save(chemin)
    return Path(chemin)


def ecritures(comptes=COMPTES):
    """Une pièce par compte, en contrepartie de la banque 512000."""
    jour = dt.date(2025, 1, 6)
    numero = 1
    for compte, libelle, ouv, clo in comptes:
        mvt = clo - ouv
        if compte == "512000" or mvt == 0:
            continue
        piece = f"BQ{numero:04d}"
        d, c = _dc(mvt)
        yield jour, "BQ", piece, compte, libelle, d, c
        yield jour, "BQ", piece, "512000", f"Contrepartie {compte}", c, d
        jour += dt.timedelta(days=17)
        numero += 1


def fr(montant):
    entier, _, dec = f"{montant:.2f}".partition(".")
    groupes = []
    while entier:
        groupes.insert(0, entier[-3:])
        entier = entier[:-3]
    return " ".join(groupes) + "," + dec


def ecrire_grand_livre_csv(chemin, comptes=COMPTES):
    """Format « titre de compte » : pas de colonne compte, montants à la française."""
    par_compte = {}
    for e in ecritures(comptes):
        par_compte.setdefault(e[3], []).append(e)
    lignes = ["Grand livre 2025", "Date;Journal;N° pièce;Libellé;Débit;Crédit"]
    for compte in sorted(par_compte):
        lignes.append(f"Compte {compte} ;;;;;")
        for date, journal, piece, _, libelle, d, c in par_compte[compte]:
            lignes.append(f"{date:%d/%m/%Y};{journal};{piece};{libelle};{fr(d) if d else ''};{fr(c) if c else ''}")
        lignes.append("Total compte;;;;;")
    Path(chemin).write_text("\n".join(lignes), encoding="utf-8")
    return Path(chemin)


def ecrire_liasse_pdf(chemin, total_actif="1 900 000,00", resultat="(150 000,00)"):
    from reportlab.lib.pagesizes import A4
    from reportlab.pdfgen import canvas

    c = canvas.Canvas(str(chemin), pagesize=A4)
    y = 800
    for texte in [
        "LIASSE FISCALE - EXERCICE 2025 - SPA EXEMPLE - NIF 000000000000000",
        "BILAN (ACTIF)                      Brut        Amort/Prov      Net N       Net N-1",
        "Immobilisations corporelles   1 200 000,00   300 000,00   900 000,00   1 000 000,00",
        f"TOTAL GENERAL ACTIF   2 200 000,00   300 000,00   {total_actif}   1 700 000,00",
        "BILAN (PASSIF)                                     N             N-1",
        "Capital émis                         1 000 000,00      1 000 000,00",
        "TOTAL I - Capitaux propres          1 050 000,00      1 200 000,00",
        "TOTAL GENERAL PASSIF                 1 900 000,00      1 700 000,00",
        "COMPTE DE RESULTAT                                 N             N-1",
        "Chiffre d'affaires                   1 900 000,00              0,00",
        f"RESULTAT NET DE L'EXERCICE           {resultat}              0,00",
    ]:
        c.drawString(40, y, texte)
        y -= 22
    c.save()
    return Path(chemin)
