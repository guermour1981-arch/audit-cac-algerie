import tempfile
from decimal import Decimal
from pathlib import Path

from django.test import SimpleTestCase

from comptabilite import lecture
from comptabilite.liasse import chercher_postes, lire_liasse

from . import exemples


class MontantTests(SimpleTestCase):
    def test_formats(self):
        cas = {
            "1 234 567,89": "1234567.89", "1.234.567,89": "1234567.89", "1,234,567.89": "1234567.89",
            "(1 500,00)": "-1500.00", "1500-": "-1500.00", "-12": "-12.00", "12 000 DA": "12000.00",
            "": "0.00", None: "0.00", 1500.5: "1500.50", "1 000,5": "1000.50", "1,234": "1234.00",
        }
        for brut, attendu in cas.items():
            with self.subTest(brut=brut):
                self.assertEqual(lecture.montant(brut), Decimal(attendu))

    def test_montant_illisible(self):
        with self.assertRaises(lecture.ErreurLecture):
            lecture.montant("abc")


class BalanceTests(SimpleTestCase):
    def test_detection_entete_deux_niveaux_et_extraction(self):
        with tempfile.TemporaryDirectory() as d:
            chemin = exemples.ecrire_balance_xlsx(Path(d) / "balance.xlsx")
            lignes = lecture.lire_lignes(chemin)
        index, corr = lecture.detecter_entete(lignes, "balance")
        self.assertEqual(index, 4)
        for champ in ("compte", "libelle", "ouverture_debit", "ouverture_credit", "mouvement_debit",
                      "mouvement_credit", "cloture_debit", "cloture_credit"):
            self.assertIn(champ, corr)
        self.assertEqual(corr["ouverture_debit"], 2)
        self.assertEqual(corr["cloture_credit"], 7)
        donnees = lecture.extraire_balance(lignes, index, corr)
        self.assertEqual(len(donnees), len(exemples.COMPTES))  # lignes de total ignorées
        caisse = next(d for d in donnees if d["compte"] == "530000")
        self.assertEqual(caisse["cloture_debit"], Decimal("50000.00"))
        self.assertEqual(sum(d["cloture_debit"] for d in donnees), sum(d["cloture_credit"] for d in donnees))

    def test_balance_simple_avec_solde_signe(self):
        lignes = [["Compte", "Libellé", "Solde"], ["101", "Capital", "-1 000,00"], ["512", "Banque", "1 000,00"]]
        index, corr = lecture.detecter_entete(lignes, "balance")
        donnees = lecture.extraire_balance(lignes, index, corr)
        self.assertEqual(donnees[0]["cloture_credit"], Decimal("1000.00"))
        self.assertEqual(donnees[1]["cloture_debit"], Decimal("1000.00"))


class GrandLivreTests(SimpleTestCase):
    def test_csv_avec_titres_de_compte(self):
        with tempfile.TemporaryDirectory() as d:
            chemin = exemples.ecrire_grand_livre_csv(Path(d) / "gl.csv")
            lignes = lecture.lire_lignes(chemin)
        index, corr = lecture.detecter_entete(lignes, "grand_livre")
        self.assertNotIn("compte", corr)
        ecritures = lecture.extraire_grand_livre(lignes, index, corr)
        attendues = list(exemples.ecritures())
        self.assertEqual(len(ecritures), len(attendues))
        self.assertEqual({e["compte"] for e in ecritures}, {e[3] for e in attendues})
        self.assertEqual(sum(e["debit"] for e in ecritures), sum(e["credit"] for e in ecritures))


class LiasseTests(SimpleTestCase):
    def test_lecture_pdf_numerique(self):
        with tempfile.TemporaryDirectory() as d:
            chemin = exemples.ecrire_liasse_pdf(Path(d) / "liasse.pdf")
            valeurs, methode, pages = lire_liasse(chemin)
        self.assertEqual(methode, "texte")
        self.assertEqual(valeurs["TOTAL_ACTIF"].montant, Decimal("1900000.00"))
        self.assertEqual(valeurs["TOTAL_ACTIF"].montant_n1, Decimal("1700000.00"))
        self.assertEqual(valeurs["TOTAL_PASSIF"].montant, Decimal("1900000.00"))
        self.assertEqual(valeurs["CAPITAUX_PROPRES"].montant, Decimal("1050000.00"))
        self.assertEqual(valeurs["CAPITAL"].montant, Decimal("1000000.00"))
        self.assertEqual(valeurs["CHIFFRE_AFFAIRES"].montant, Decimal("1900000.00"))
        self.assertEqual(valeurs["RESULTAT_NET"].montant, Decimal("-150000.00"))

    def test_ocr_plafonne_la_confiance(self):
        valeurs = chercher_postes([(1, "TOTAL GENERAL PASSIF 1 900 000,00 1 700 000,00")], "ocr")
        self.assertLessEqual(valeurs["TOTAL_PASSIF"].confiance, 0.7)
