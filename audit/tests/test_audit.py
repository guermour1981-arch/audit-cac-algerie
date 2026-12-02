import datetime as dt
import shutil
import tempfile
from decimal import Decimal
from pathlib import Path
from types import SimpleNamespace

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import SimpleTestCase, TestCase, override_settings
from django.urls import reverse

from audit import calculs
from audit.models import FeuilleTravail, Seuil
from audit.views import base_proposee
from comptabilite.models import Import
from comptabilite.services import importer
from comptabilite.tests import exemples
from controles.models import Anomalie
from dossiers.models import Entite, Mission

D = Decimal
MEDIA = tempfile.mkdtemp()


def lignes(comptes=exemples.COMPTES):
    """Lignes de balance en mémoire, au même format que LigneBalance."""
    return [
        SimpleNamespace(compte=c, libelle=lib, ouverture_debit=od, ouverture_credit=oc,
                        mouvement_debit=md, mouvement_credit=mc, cloture_debit=cd, cloture_credit=cc)
        for c, lib, od, oc, md, mc, cd, cc in exemples.lignes_balance(comptes)
    ]


class CalculsTests(SimpleTestCase):
    def test_bases(self):
        bases = calculs.montants_de_base(lignes())
        self.assertEqual(bases["chiffre_affaires"], D("1900000"))
        self.assertEqual(bases["total_actif"], D("1900000"))
        self.assertEqual(bases["resultat_avant_impot"], D("-150000"))
        self.assertEqual(bases["total_charges"], D("2050000"))
        self.assertEqual(bases["capitaux_propres"], D("1050000"))

    def test_resultat_avant_impot_reintegre_l_impot(self):
        comptes = list(exemples.COMPTES) + [("695000", "Impôts sur les bénéfices", D("0"), D("50000")),
                                            ("444000", "IBS à payer", D("0"), D("-50000"))]
        bases = calculs.montants_de_base(lignes(comptes))
        self.assertEqual(bases["resultat_avant_impot"], D("-150000"))

    def test_seuils(self):
        s = calculs.calculer_seuils(D("1900000"), D("1"), D("75"), D("5"))
        self.assertEqual((s.signification, s.execution, s.insignifiant), (D("19000"), D("14250"), D("950")))
        # Base négative : valeur absolue.
        self.assertEqual(calculs.calculer_seuils(D("-150000"), D("10"), D("50"), D("5")).signification, D("15000"))

    def test_base_proposee_ecarte_un_resultat_deficitaire(self):
        self.assertEqual(base_proposee(calculs.montants_de_base(lignes())), "chiffre_affaires")
        self.assertEqual(base_proposee({"resultat_avant_impot": D("100000"), "chiffre_affaires": D("2000000")}),
                         "resultat_avant_impot")
        self.assertTrue(calculs.alertes_base("resultat_avant_impot", D("-150000"), {}))

    def test_revue_sans_n1_compare_a_l_ouverture(self):
        sections, source = calculs.revue_analytique(lignes(), None, D("14250"), D("20"))
        self.assertEqual(source, "ouverture N")
        par_compte = {l.compte: l for s in sections for l in s.lignes}
        banque = par_compte["512000"]
        self.assertEqual((banque.n, banque.n1, banque.variation), (D("300000"), D("700000"), D("-400000")))
        self.assertTrue(banque.significative)
        self.assertTrue(par_compte["310000"].significative)  # compte nouveau
        self.assertIsNone(par_compte["700000"].n1)  # produits : pas de N-1 sans mission précédente
        self.assertFalse(par_compte["700000"].significative)
        self.assertFalse(par_compte["101000"].significative)  # pas de variation
        self.assertEqual(banque.section, "ARE")

    def test_revue_avec_n1(self):
        n1 = [(c, l, o, o if c[0] in "12345" else D("0")) for c, l, o, _ in exemples.COMPTES]
        n1 = [(c, l, o, D("-1500000") if c == "700000" else clo) for c, l, o, clo in n1]
        sections, source = calculs.revue_analytique(lignes(), lignes(n1), D("14250"), D("20"))
        self.assertEqual(source, "balance N-1")
        ventes = next(l for s in sections for l in s.lignes if l.compte == "700000")
        self.assertEqual(ventes.n1, D("-1500000"))
        self.assertTrue(ventes.significative)  # -400 000, +26,7 %

    def test_sans_seuil_rien_n_est_significatif(self):
        sections, _ = calculs.revue_analytique(lignes(), None, None)
        self.assertFalse(any(l.significative for s in sections for l in s.lignes))

    def test_ratios(self):
        r = {x["code"]: x for x in calculs.ratios_compares(lignes())}
        self.assertAlmostEqual(float(r["marge_nette"]["n"]), -7.89, places=2)
        self.assertAlmostEqual(float(r["delai_clients"]["n"]), 400000 / 1900000 * 360, places=4)
        self.assertIsNone(r["marge_nette"]["n1"])


@override_settings(MEDIA_ROOT=MEDIA)
class ParcoursAuditTests(TestCase):
    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(MEDIA, ignore_errors=True)

    def setUp(self):
        self.user = get_user_model().objects.create_user("kahina", password="mot-de-passe-solide-2026")
        self.client.force_login(self.user)
        self.entite = Entite.objects.create(raison_sociale="SPA Exemple", forme_juridique="SPA", capital_social=1000000)
        self.mission = Mission.objects.create(entite=self.entite, exercice_debut=dt.date(2025, 1, 1), exercice_fin=dt.date(2025, 12, 31))
        self.tmp = tempfile.mkdtemp()
        chemin = exemples.ecrire_balance_xlsx(Path(self.tmp) / "balance.xlsx")
        imp = Import.objects.create(mission=self.mission, type_fichier="balance", nom_original=chemin.name,
                                    fichier=SimpleUploadedFile(chemin.name, chemin.read_bytes()))
        importer(imp)

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def presentes(self, controle):
        return Anomalie.objects.filter(mission=self.mission, controle=controle, toujours_presente=True)

    def fixer_seuil(self, **donnees):
        valeurs = {"base": "chiffre_affaires", "montant_base": "1900000", "taux": "1", "taux_execution": "75",
                   "taux_insignifiant": "5", "seuil_variation_pct": "20",
                   "justification": "Résultat déficitaire : chiffre d'affaires retenu."}
        valeurs.update(donnees)
        return self.client.post(reverse("audit:seuil", args=[self.mission.pk]), valeurs)

    def test_seuil_puis_revue_analytique(self):
        self.assertTrue(self.presentes("SEUIL").exists())
        self.assertFalse(self.presentes("VARIATION").exists())
        page = self.client.get(reverse("audit:seuil", args=[self.mission.pk]))
        self.assertEqual(page.status_code, 200)
        self.assertEqual(page.context["form"].initial["base"], "chiffre_affaires")

        reponse = self.fixer_seuil()
        self.assertRedirects(reponse, reverse("audit:revue", args=[self.mission.pk]))
        seuil = Seuil.objects.get(mission=self.mission)
        self.assertEqual(seuil.seuil_signification, D("19000"))
        self.assertEqual(seuil.seuil_execution, D("14250"))
        self.assertFalse(seuil.base_modifiee)
        self.assertFalse(self.presentes("SEUIL").exists())
        banque = self.presentes("VARIATION").get(compte="512000")
        self.assertEqual(banque.gravite, "importante")
        self.assertEqual(banque.section_dossier, "ARE")
        self.assertIn("NAA 520", banque.reference)

    def test_seuil_justification_obligatoire_et_base_corrigee(self):
        self.assertEqual(self.fixer_seuil(justification="").status_code, 200)
        self.assertFalse(Seuil.objects.exists())
        self.fixer_seuil(montant_base="1800000")
        self.assertTrue(Seuil.objects.get().base_modifiee)

    def test_feuille_de_travail(self):
        self.fixer_seuil()
        url = reverse("audit:feuille", args=[self.mission.pk, "ARE"])
        page = self.client.get(url)
        self.assertEqual(page.status_code, 200)
        self.assertContains(page, "512000")
        # Terminer avec des anomalies ouvertes : refusé.
        reponse = self.client.post(url, {"statut": "terminee", "travaux": "Circularisation BEA.", "conclusion": "RAS"})
        self.assertEqual(reponse.status_code, 200)
        self.assertFalse(FeuilleTravail.objects.filter(statut="terminee").exists())
        for a in self.presentes("VARIATION").filter(section_dossier="ARE"):
            a.statut, a.justification = Anomalie.Statut.JUSTIFIEE, "Remboursement d'emprunt, confirmé par la banque."
            a.save()
        reponse = self.client.post(url, {"statut": "terminee", "travaux": "Circularisation BEA.", "conclusion": "RAS"})
        self.assertEqual(reponse.status_code, 302)
        self.assertEqual(FeuilleTravail.objects.get(mission=self.mission, section="ARE").statut, "terminee")
        self.assertEqual(self.client.get(reverse("audit:feuille", args=[self.mission.pk, "XXX"])).status_code, 404)

    def test_pages(self):
        for url in (reverse("audit:revue", args=[self.mission.pk]), self.mission.get_absolute_url()):
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, 200)
        self.fixer_seuil()
        page = self.client.get(self.mission.get_absolute_url())
        self.assertContains(page, "Feuilles de travail du dossier annuel")
        self.assertContains(page, "19 000,00")
        self.assertContains(self.client.get(reverse("audit:revue", args=[self.mission.pk])), "à expliquer")
