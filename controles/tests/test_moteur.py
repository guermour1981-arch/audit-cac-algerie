import datetime as dt
import shutil
import tempfile
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse

from comptabilite.models import Import
from comptabilite.services import importer
from comptabilite.tests import exemples
from controles.models import Anomalie
from dossiers.models import Entite, Mission

MEDIA = tempfile.mkdtemp()


@override_settings(MEDIA_ROOT=MEDIA)
class ParcoursCompletTests(TestCase):
    """Import des trois fichiers exemples, puis contrôles : aucun écart attendu."""

    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(MEDIA, ignore_errors=True)

    def setUp(self):
        self.user = get_user_model().objects.create_user("kahina", password="mot-de-passe-solide-2026")
        self.entite = Entite.objects.create(raison_sociale="SPA Exemple", forme_juridique="SPA", capital_social=1000000)
        self.mission = Mission.objects.create(
            entite=self.entite, exercice_debut=dt.date(2025, 1, 1), exercice_fin=dt.date(2025, 12, 31),
            date_reception_comptes=dt.date(2026, 3, 15), date_assemblee=dt.date(2026, 6, 15),
        )
        self.tmp = tempfile.mkdtemp()

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def _importer(self, type_fichier, chemin):
        imp = Import.objects.create(
            mission=self.mission, type_fichier=type_fichier, nom_original=chemin.name,
            fichier=SimpleUploadedFile(chemin.name, chemin.read_bytes()),
        )
        return importer(imp)

    def _tout_importer(self, comptes=exemples.COMPTES, **liasse):
        from pathlib import Path

        self._importer("balance", exemples.ecrire_balance_xlsx(Path(self.tmp) / "balance.xlsx", comptes))
        self._importer("grand_livre", exemples.ecrire_grand_livre_csv(Path(self.tmp) / "gl.csv", comptes))
        self._importer("liasse", exemples.ecrire_liasse_pdf(Path(self.tmp) / "liasse.pdf", **liasse))

    def anomalies(self, controle):
        return Anomalie.objects.filter(mission=self.mission, controle=controle, toujours_presente=True)

    def test_dossier_conforme(self):
        self._tout_importer()
        self.assertEqual(self.mission.balance.count(), len(exemples.COMPTES))
        self.assertEqual(self.mission.liasse.count(), 6)
        for controle in ("BAL_EQUILIBRE", "BAL_LIGNE", "GL_EQUILIBRE", "GL_PIECE", "GL_BALANCE",
                         "BILAN_EQUILIBRE", "LIASSE", "SENS_ANORMAL", "CP_QUART_CAPITAL"):
            self.assertFalse(self.anomalies(controle).exists(), controle)
        self.assertTrue(self.anomalies("DELAI_AG").exists())
        self.assertTrue(self.anomalies("DELAI_45J").exists())

    def test_ecarts_detectes(self):
        comptes = [list(c) for c in exemples.COMPTES]
        caisse = next(c for c in comptes if c[0] == "530000")
        caisse[3] = Decimal("-20000")  # caisse créditrice
        banque = next(c for c in comptes if c[0] == "512000")
        banque[3] += Decimal("70000")  # garde la balance équilibrée
        self._tout_importer([tuple(c) for c in comptes], total_actif="2 000 000,00")
        self.assertTrue(self.anomalies("SENS_ANORMAL").filter(compte="530000").exists())
        self.assertTrue(self.anomalies("LIASSE").filter(cle="LIASSE:TOTAL_ACTIF").exists())

    def test_justification_conservee_apres_relance(self):
        from controles.moteur import executer

        self._tout_importer(total_actif="2 000 000,00")
        a = self.anomalies("LIASSE").get(cle="LIASSE:TOTAL_ACTIF")
        a.statut, a.justification = Anomalie.Statut.JUSTIFIEE, "Erreur de saisie dans la liasse, corrigée."
        a.save()
        executer(self.mission)
        a.refresh_from_db()
        self.assertEqual(a.statut, Anomalie.Statut.JUSTIFIEE)
        self.assertTrue(a.toujours_presente)

    def test_ouverture_n1(self):
        from pathlib import Path

        self._importer("balance", exemples.ecrire_balance_xlsx(Path(self.tmp) / "b.xlsx"))
        n1 = self.mission
        self.mission = Mission.objects.create(
            entite=self.entite, exercice_debut=dt.date(2026, 1, 1), exercice_fin=dt.date(2026, 12, 31),
        )
        self.assertEqual(self.mission.mission_precedente, n1)
        # Balance 2026 dont l'ouverture reprend l'ouverture 2025 au lieu de la clôture : écarts attendus.
        self._importer("balance", exemples.ecrire_balance_xlsx(Path(self.tmp) / "b2.xlsx"))
        self.assertTrue(self.anomalies("OUVERTURE_N1").filter(compte="512000").exists())

    def test_pages_web(self):
        self._tout_importer()
        self.client.force_login(self.user)
        for url in (reverse("dossiers:accueil"), self.entite.get_absolute_url(), self.mission.get_absolute_url(),
                    reverse("comptabilite:balance", args=[self.mission.pk]),
                    reverse("comptabilite:liasse_poste", args=[self.mission.pk, "TOTAL_ACTIF"])):
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, 200)
        page = self.client.get(self.mission.get_absolute_url()).content.decode()
        self.assertIn("1\u202f900\u202f000,00", page)

    def test_import_par_formulaire_et_correspondance_manuelle(self):
        self.client.force_login(self.user)
        contenu = "Cpt;Nom;Montant D;Montant C\n512;Banque;1000;\n101;Capital;;1000\n".encode()
        reponse = self.client.post(
            reverse("comptabilite:import_ajouter", args=[self.mission.pk]),
            {"type_fichier": "balance", "fichier": SimpleUploadedFile("b.csv", contenu)},
        )
        self.assertEqual(reponse.status_code, 302)
        self.assertEqual(self.mission.balance.count(), 2)

    def test_connexion_obligatoire(self):
        reponse = self.client.get(self.mission.get_absolute_url())
        self.assertEqual(reponse.status_code, 302)
        self.assertIn(reverse("login"), reponse["Location"])
