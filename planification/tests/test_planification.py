import datetime as dt
import shutil
import tempfile
from decimal import Decimal
from pathlib import Path

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse

from comptabilite.models import Import
from comptabilite.services import importer
from comptabilite.tests import exemples
from controles.models import Anomalie
from controles.moteur import executer
from dossiers.models import Entite, Mission
from planification import analytique
from planification import seuil as calcul
from planification.models import SeuilSignification

D = Decimal
MEDIA = tempfile.mkdtemp()

# Exercice N-1 fictif : clôture N-1 = ouverture N des exemples, avec un compte de résultat.
COMPTES_N1 = [
    ("101000", "Capital émis", D("-1000000"), D("-1000000")),
    ("106000", "Réserves", D("-100000"), D("-100000")),
    ("164000", "Emprunts", D("-500000"), D("-500000")),
    ("215000", "Installations techniques", D("1200000"), D("1200000")),
    ("281500", "Amortissements", D("-100000"), D("-200000")),
    ("512000", "Banque BEA", D("500000"), D("700000")),
    ("600000", "Achats consommés", D("0"), D("700000")),
    ("620000", "Services extérieurs", D("0"), D("500000")),
    ("681000", "Dotations aux amortissements", D("0"), D("100000")),
    ("700000", "Ventes de marchandises", D("0"), D("-1400000")),
]


class CalculDuSeuilTests(TestCase):
    def test_trois_seuils_arrondis_au_dinar(self):
        self.assertEqual(
            calcul.calculer(D("1900000"), D("1"), D("70"), D("5")),
            (D("19000"), D("13300"), D("950")),
        )

    def test_base_suggeree(self):
        class L:
            def __init__(self, compte, solde):
                self.compte = compte
                self.cloture_debit, self.cloture_credit = (solde, D(0)) if solde >= 0 else (D(0), -solde)

        perte = [L(c, clo) for c, _, _, clo in exemples.COMPTES]
        spa = Entite(forme_juridique="SPA")
        self.assertEqual(calcul.base_suggeree(spa, perte), "CA")  # résultat déficitaire
        benefice = [L("700000", D("-1000000")), L("600000", D("800000")), L("695000", D("50000"))]
        self.assertEqual(calcul.base_suggeree(spa, benefice), "RAI")
        self.assertEqual(calcul.montants_des_bases(benefice)["RAI"], D("200000"))  # avant l'impôt de 50 000
        self.assertEqual(calcul.base_suggeree(Entite(forme_juridique="ASSO"), benefice), "TOTAL_CHARGES")

    def test_rubriques(self):
        self.assertEqual(analytique.rubrique_du_compte("281500"), "IMMO_CORP")
        self.assertEqual(analytique.rubrique_du_compte("491000"), "CLIENTS")
        self.assertEqual(analytique.rubrique_du_compte("495000"), "AUTRES_TIERS")
        self.assertEqual(analytique.rubrique_du_compte("603000"), "ACHATS")
        self.assertEqual(analytique.rubrique_du_compte("890000"), "AUTRES_8")


@override_settings(MEDIA_ROOT=MEDIA)
class PlanificationTests(TestCase):
    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(MEDIA, ignore_errors=True)

    def setUp(self):
        self.user = get_user_model().objects.create_user("kahina", password="mot-de-passe-solide-2026")
        self.client.force_login(self.user)
        self.entite = Entite.objects.create(raison_sociale="SPA Exemple", forme_juridique="SPA", capital_social=1000000)
        self.tmp = Path(tempfile.mkdtemp())

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def _mission(self, annee):
        return Mission.objects.create(
            entite=self.entite, exercice_debut=dt.date(annee, 1, 1), exercice_fin=dt.date(annee, 12, 31),
        )

    def _balance(self, mission, comptes):
        chemin = exemples.ecrire_balance_xlsx(self.tmp / f"balance{mission.annee}.xlsx", comptes)
        imp = Import.objects.create(
            mission=mission, type_fichier="balance", nom_original=chemin.name,
            fichier=SimpleUploadedFile(chemin.name, chemin.read_bytes()),
        )
        importer(imp)

    def _fixer_seuil(self, mission, **donnees):
        valeurs = {
            "base": "CA", "montant_base": "", "taux": "1", "taux_planification": "70",
            "taux_negligeable": "5", "variation_significative": "10",
            "justification": "Résultat déficitaire : le chiffre d'affaires est la base la plus stable.",
        }
        valeurs.update(donnees)
        return self.client.post(reverse("planification:seuil", args=[mission.pk]), valeurs)

    def test_pages_sans_balance(self):
        m = self._mission(2025)
        for nom in ("planification:seuil", "planification:revue_analytique"):
            self.assertEqual(self.client.get(reverse(nom, args=[m.pk])).status_code, 200)
        reponse = self._fixer_seuil(m)
        self.assertContains(reponse, "saisissez le montant de la base")
        self._fixer_seuil(m, montant_base="5000000")
        self.assertEqual(m.seuil.seuil_global, D("50000"))

    def test_seuil_depuis_la_balance_et_revue_analytique(self):
        m = self._mission(2025)
        self._balance(m, exemples.COMPTES)
        page = self.client.get(reverse("planification:seuil", args=[m.pk]))
        self.assertContains(page, "proposée")
        self.assertEqual(page.context["form"].initial["base"], "CA")

        # Sans seuil, la revue analytique ne qualifie aucune variation.
        self.assertFalse(Anomalie.objects.filter(mission=m, controle="ANALYTIQUE").exists())

        self.assertRedirects(self._fixer_seuil(m), reverse("planification:seuil", args=[m.pk]))
        s = SeuilSignification.objects.get(mission=m)
        self.assertEqual(s.montant_base, D("1900000"))
        self.assertEqual((s.seuil_global, s.seuil_planification, s.seuil_negligeable), (D("19000"), D("13300"), D("950")))
        self.assertEqual(s.etabli_par, self.user)

        # N-1 tiré des soldes d'ouverture : seules les rubriques de bilan sont comparées.
        # Les capitaux propres varient de la perte de l'exercice (150 000).
        variations = {a.cle: a for a in Anomalie.objects.filter(mission=m, controle="ANALYTIQUE")}
        self.assertEqual(
            set(variations),
            {"ANALYTIQUE:" + c for c in ("IMMO_CORP", "STOCKS", "CLIENTS", "TRESORERIE", "CAPITAUX_PROPRES", "FOURNISSEURS")},
        )
        treso = variations["ANALYTIQUE:TRESORERIE"]
        self.assertEqual(treso.montant, D("-350000"))
        self.assertEqual(treso.gravite, "importante")
        self.assertEqual(treso.section_dossier, "ARE")
        self.assertIn("-50,0 %", treso.detail)

        page = self.client.get(reverse("planification:revue_analytique", args=[m.pk]))
        self.assertContains(page, "6 variations à expliquer")
        self.assertContains(page, "soldes d&#x27;ouverture")
        ratios = {r["code"]: r for r in page.context["ratios"]}
        self.assertAlmostEqual(float(ratios["marge_brute"]["n"]), 52.63, places=2)
        self.assertAlmostEqual(float(ratios["delai_clients"]["n"]), 75.79, places=2)
        self.assertIsNone(ratios["marge_brute"]["n1"])
        self.assertIsNotNone(ratios["liquidite_generale"]["n"])

        # Une explication saisie est conservée quand on relance les contrôles.
        self.client.post(reverse("controles:anomalie", args=[treso.pk]),
                         {"statut": "justifiee", "justification": "Remboursement anticipé du fournisseur X."})
        executer(m)
        treso.refresh_from_db()
        self.assertEqual(treso.statut, "justifiee")
        self.assertTrue(treso.toujours_presente)

        # Un seuil plus élevé fait disparaître les variations sous le seuil de planification.
        self._fixer_seuil(m, taux="2", taux_planification="75")  # 38 000 → planification 28 500
        self._fixer_seuil(m, base="TOTAL_ACTIF", taux="10")      # hors fourchette, mais permis
        s.refresh_from_db()
        self.assertEqual(s.seuil_planification, D("133000"))
        self.assertTrue(s.taux_hors_fourchette)
        presentes = set(Anomalie.objects.filter(mission=m, controle="ANALYTIQUE", toujours_presente=True)
                        .values_list("cle", flat=True))
        self.assertEqual(presentes, {"ANALYTIQUE:" + c for c in ("STOCKS", "CLIENTS", "TRESORERIE", "CAPITAUX_PROPRES", "FOURNISSEURS")})

    def test_comparatif_avec_la_mission_precedente(self):
        n1 = self._mission(2024)
        self._balance(n1, COMPTES_N1)
        m = self._mission(2025)
        self.assertEqual(m.mission_precedente, n1)
        self._balance(m, exemples.COMPTES)
        lignes, source = analytique.comparatif(m, list(m.balance.all()))
        self.assertIn("2024", source)
        par_code = {l.code: l for l in lignes}
        self.assertEqual((par_code["CA"].n, par_code["CA"].n1), (D("1900000"), D("1400000")))
        self.assertEqual(par_code["CHARGES_PERSONNEL"].n1, D("0"))
        self.assertIsNone(par_code["CHARGES_PERSONNEL"].variation)
        self.assertEqual(par_code["IMMO_CORP"].n1, D("1000000"))
        # Résultat inclus : perte de 150 000 en N, bénéfice de 100 000 en N-1.
        self.assertEqual((par_code["CAPITAUX_PROPRES"].n, par_code["CAPITAUX_PROPRES"].n1), (D("1050000"), D("1200000")))
        self.assertFalse(par_code["CA"].bilan)

        ratios = {r["code"]: r for r in analytique.ratios(m, list(m.balance.all()))}
        self.assertAlmostEqual(float(ratios["marge_brute"]["n1"]), 50.0)
        self.assertAlmostEqual(float(ratios["autonomie_financiere"]["n1"]), 1200000 / 1700000 * 100, places=4)

        self._fixer_seuil(m)
        cles = set(Anomalie.objects.filter(mission=m, controle="ANALYTIQUE").values_list("cle", flat=True))
        self.assertIn("ANALYTIQUE:CA", cles)               # +35,7 %
        self.assertIn("ANALYTIQUE:CHARGES_PERSONNEL", cles)  # nouvelle charge de 300 000
        page = self.client.get(reverse("dossiers:mission", args=[m.pk]))
        self.assertContains(page, "19 000,00")
