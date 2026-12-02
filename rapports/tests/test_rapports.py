import datetime as dt
import shutil
import tempfile
from decimal import Decimal
from io import BytesIO
from pathlib import Path
from unittest import skipUnless

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import SimpleTestCase, TestCase, override_settings
from django.urls import reverse

from comptabilite.models import Import
from comptabilite.services import importer
from comptabilite.tests import exemples
from controles.models import Anomalie
from dossiers.models import Cabinet, Entite, Mission, PieceDossier
from rapports import export, redaction
from rapports.lettres import montant_en_lettres, montant_en_lettres_langue
from rapports.models import ConventionReglementee, ParagrapheComplementaire, QuestionCle, Rapport

D = Decimal
MEDIA = tempfile.mkdtemp()
OP = Rapport.Opinion


class LettresTests(SimpleTestCase):
    def test_montants(self):
        cas = {
            D("0"): "zéro dinar algérien",
            D("21"): "vingt et un dinars algériens",
            D("71"): "soixante et onze dinars algériens",
            D("80"): "quatre-vingts dinars algériens",
            D("81"): "quatre-vingt-un dinars algériens",
            D("200"): "deux cents dinars algériens",
            D("201"): "deux cent un dinars algériens",
            D("80000"): "quatre-vingt mille dinars algériens",
            D("1000000"): "un million de dinars algériens",
            D("44921350"): "quarante-quatre millions neuf cent vingt et un mille trois cent cinquante dinars algériens",
            D("150000.50"): "cent cinquante mille dinars algériens et cinquante centimes",
            D("-1"): "moins un dinar algérien",
        }
        for montant, attendu in cas.items():
            with self.subTest(montant=montant):
                self.assertEqual(montant_en_lettres(montant), attendu)


class LettresAutresLanguesTests(SimpleTestCase):
    def test_anglais(self):
        self.assertEqual(montant_en_lettres_langue(D("1900000"), "en"), "one million nine hundred thousand Algerian dinars")
        self.assertEqual(montant_en_lettres_langue(D("150000.50"), "en"),
                         "one hundred and fifty thousand Algerian dinars and fifty centimes")

    def test_arabe(self):
        self.assertEqual(montant_en_lettres_langue(D("1900000"), "ar"), "مليون وتسعمائة ألف دينار جزائري")
        self.assertEqual(montant_en_lettres_langue(D("1200000"), "ar"), "مليون ومائتا ألف دينار جزائري")
        self.assertEqual(montant_en_lettres_langue(D("3000"), "ar"), "ثلاثة آلاف دينار جزائري")
        self.assertEqual(montant_en_lettres_langue(D("21"), "ar"), "واحد وعشرون دينار جزائري")


class PropositionOpinionTests(SimpleTestCase):
    def test_matrice_naa_705(self):
        N = Rapport.Nature
        self.assertEqual(redaction.proposer_opinion(False, N.ANOMALIES, True), OP.SANS_RESERVE)
        self.assertEqual(redaction.proposer_opinion(True, N.ANOMALIES, False), OP.AVEC_RESERVE)
        self.assertEqual(redaction.proposer_opinion(True, N.ANOMALIES, True), OP.DEFAVORABLE)
        self.assertEqual(redaction.proposer_opinion(True, N.LIMITATION, False), OP.AVEC_RESERVE)
        self.assertEqual(redaction.proposer_opinion(True, N.LIMITATION, True), OP.IMPOSSIBILITE)


@override_settings(MEDIA_ROOT=MEDIA)
class BaseRapports(TestCase):
    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(MEDIA, ignore_errors=True)

    def setUp(self):
        self.user = get_user_model().objects.create_user("kahina", password="mot-de-passe-solide-2026")
        self.client.force_login(self.user)
        Cabinet.objects.create(nom="Cabinet Exemple", numero_agrement="CAC-001", numero_inscription="123",
                               adresse="1 rue d'Alger, Alger")
        self.entite = Entite.objects.create(raison_sociale="SPA Exemple", forme_juridique="SPA", capital_social=1000000)
        self.mission = Mission.objects.create(
            entite=self.entite, exercice_debut=dt.date(2025, 1, 1), exercice_fin=dt.date(2025, 12, 31),
            date_arrete_comptes=dt.date(2026, 3, 10), date_assemblee=dt.date(2026, 6, 15),
        )
        self.tmp = tempfile.mkdtemp()
        chemin = exemples.ecrire_balance_xlsx(Path(self.tmp) / "balance.xlsx")
        importer(Import.objects.create(mission=self.mission, type_fichier="balance", nom_original=chemin.name,
                                       fichier=SimpleUploadedFile(chemin.name, chemin.read_bytes())))

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def url(self, type_="general"):
        return reverse("rapports:rapport", args=[self.mission.pk, type_])

    def parametres(self, **valeurs):
        donnees = {"opinion": "sans_reserve", "nature_modification": "", "fondement_modification": "",
                   "destinataire": "À l'assemblée générale des actionnaires de SPA Exemple", "lieu": "Alger",
                   "date_rapport": "2026-04-20"}
        donnees.update(valeurs)
        return self.client.post(self.url(), donnees)

    def rapport(self, type_=Rapport.Type.GENERAL):
        return Rapport.objects.get(mission=self.mission, type=type_)

    def texte(self, r):
        return "\n".join(f"{s.titre}\n{s.texte}" for s in redaction.sections(r))


class RapportsTests(BaseRapports):
    def test_page_et_valeurs_par_defaut(self):
        page = self.client.get(self.url())
        self.assertEqual(page.status_code, 200)
        r = self.rapport()
        self.assertEqual(r.destinataire, "À l'assemblée générale des actionnaires de SPA Exemple")
        texte = self.texte(r)
        self.assertIn("Partie 1 – Rapport sur l'audit des états financiers", texte)
        self.assertIn("Partie 2 – Vérifications et informations spécifiques", texte)
        self.assertIn("un million neuf cent mille dinars algériens", texte)
        self.assertIn("résultat net déficitaire de 150 000,00 DA (cent cinquante mille dinars algériens)", texte)
        self.assertIn("vaut une certification sans réserve", texte)
        self.assertIn("arrêtés par le conseil d'administration le 10 mars 2026", texte)
        self.assertNotIn("Questions clés", texte)

    def test_opinion_avec_reserve_et_libelles(self):
        reponse = self.parametres(opinion="avec_reserve")
        self.assertEqual(reponse.status_code, 200)  # nature obligatoire
        self.parametres(opinion="avec_reserve", nature_modification="anomalies",
                        fondement_modification="Les stocks sont surévalués de 120 000 DA.")
        texte = self.texte(self.rapport())
        self.assertIn("Opinion avec réserve\n", texte)
        self.assertIn("à l'exception des incidences du problème décrit dans la section « Fondement de l'opinion avec réserve »", texte)
        self.assertIn("Les stocks sont surévalués de 120 000 DA.", texte)
        self.assertIn("vaut une certification avec réserve", texte)

    def test_impossibilite(self):
        self.parametres(opinion="impossibilite", nature_modification="limitation", incidence_diffuse="on",
                        inclure_questions_cles="on", fondement_modification="Inventaire physique non observé.")
        texte = self.texte(self.rapport())
        self.assertIn("Nous n'exprimons pas d'opinion", texte)
        self.assertIn("vaut un refus de certifier", texte)
        self.assertNotIn("Questions clés de l'audit", texte)  # NAA 705 § 14

    def test_questions_cles_et_observations(self):
        self.parametres(inclure_questions_cles="on")
        r = self.rapport()
        reponse = self.client.post(reverse("rapports:question_ajouter", args=[self.mission.pk]), {
            "titre": "Évaluation des stocks", "raison": "Montant élevé.", "reponse": "Observation de l'inventaire.",
            "justifie_reserve": "on",
        })
        self.assertEqual(reponse.status_code, 302)
        self.assertFalse(QuestionCle.objects.exists())  # refusée : NAA 701 § 12
        self.client.post(reverse("rapports:question_ajouter", args=[self.mission.pk]), {
            "titre": "Évaluation des stocks", "raison": "Montant élevé.", "reponse": "Observation de l'inventaire.",
            "renvoi_note": "3.2",
        })
        self.client.post(reverse("rapports:paragraphe_ajouter", args=[self.mission.pk]), {
            "type": "observation", "titre": "Continuité d'exploitation",
            "texte": "Nous attirons votre attention sur la perte de l'exercice.", "renvoi_note": "1",
        })
        texte = self.texte(r)
        self.assertIn("Questions clés de l'audit", texte)
        self.assertIn("Évaluation des stocks (note 3.2 de l'annexe)", texte)
        self.assertIn("Paragraphe d'observations", texte)
        self.assertIn("perte de l'exercice (note 1 de l'annexe). Notre opinion n'est pas modifiée à l'égard de ce point.", texte)
        ordre = [s.code for s in redaction.sections(r)]
        self.assertLess(ordre.index("opinion"), ordre.index("observations"))
        self.assertLess(ordre.index("observations"), ordre.index("questions_cles"))
        p = ParagrapheComplementaire.objects.get()
        self.client.post(reverse("rapports:supprimer", args=[self.mission.pk, "paragraphe", p.pk]))
        self.assertFalse(ParagrapheComplementaire.objects.exists())

    def test_textes_retouches_et_retablis(self):
        self.parametres()
        r = self.rapport()
        self.client.post(reverse("rapports:textes", args=[self.mission.pk, "general"]), {"texte_irregularites": "Texte retouché."})
        r.refresh_from_db()
        self.assertEqual(r.textes, {"fr": {"irregularites": "Texte retouché."}})
        self.assertIn("Texte retouché.", self.texte(r))
        self.client.post(reverse("rapports:textes", args=[self.mission.pk, "general"]), {"retablir": "irregularites"})
        r.refresh_from_db()
        self.assertEqual(r.textes, {})

    def test_blocages(self):
        self.client.get(self.url())
        r = self.rapport()
        self.assertTrue(any("date du rapport" in b for b in redaction.blocages(r, Cabinet.objects.first())))
        self.parametres()
        r.refresh_from_db()
        self.assertEqual(redaction.blocages(r, Cabinet.objects.first()), [])
        Anomalie.objects.create(mission=self.mission, controle="TEST", cle="TEST:1", famille="integrite",
                                gravite="bloquante", titre="Balance déséquilibrée", montant=D("5000"))
        self.assertTrue(redaction.blocages(r, Cabinet.objects.first()))
        reponse = self.client.get(reverse("rapports:exporter", args=[self.mission.pk, "general", "docx"]))
        self.assertRedirects(reponse, self.url())
        self.assertTrue(any("cabinet" in b for b in redaction.blocages(r, None)))

    def test_export_word(self):
        self.parametres()
        reponse = self.client.get(reverse("rapports:exporter", args=[self.mission.pk, "general", "docx"]))
        self.assertEqual(reponse.status_code, 200)
        from docx import Document

        doc = Document(BytesIO(reponse.content))
        texte = "\n".join(p.text for p in doc.paragraphs)
        self.assertIn("Rapport général du commissaire aux comptes", texte)
        self.assertIn("Fait à Alger, le 20 avril 2026", texte)
        self.assertIn("Agrément n° CAC-001", texte)
        self.assertIn("Cabinet Exemple", doc.sections[0].header.paragraphs[0].text)

    def test_rapport_special(self):
        self.client.post(self.url("special"), {"destinataire": "Aux actionnaires", "lieu": "Alger", "date_rapport": "2026-04-20"})
        r = self.rapport(Rapport.Type.SPECIAL)
        self.assertIn("ne nous a été donné avis d'aucune convention", self.texte(r))
        self.assertIn("l'article 628 du code de commerce", self.texte(r))
        self.client.post(reverse("rapports:convention_ajouter", args=[self.mission.pk]), {
            "personne_interessee": "M. A.", "qualite": "Administrateur", "objet": "Bail du siège social",
            "montant": "1200000", "conclue_exercice": "on",
        })
        c = ConventionReglementee.objects.get()
        self.assertFalse(c.autorisee)
        texte = self.texte(r)
        self.assertIn("Conventions conclues sans autorisation préalable", texte)
        self.assertIn("1 200 000,00 DA (un million deux cent mille dinars algériens)", texte)
        reponse = self.client.get(reverse("rapports:exporter", args=[self.mission.pk, "special", "docx"]))
        self.assertEqual(reponse.status_code, 200)

    @skipUnless(export.soffice(), "LibreOffice absent")
    def test_export_pdf_archive_au_dossier(self):
        self.parametres()
        reponse = self.client.get(reverse("rapports:exporter", args=[self.mission.pk, "general", "pdf"]))
        self.assertEqual(reponse.status_code, 200)
        self.assertTrue(reponse.content.startswith(b"%PDF"))
        piece = PieceDossier.objects.get(mission=self.mission)
        self.assertEqual(piece.reference, "RCb")

    def test_mission_affiche_les_liens(self):
        self.assertContains(self.client.get(self.mission.get_absolute_url()), "Rapport spécial (conventions réglementées)")

    def test_sarl_articles_584_et_585(self):
        self.entite.forme_juridique = "SARL"
        self.entite.save()
        self.parametres()
        texte = self.texte(self.rapport())
        self.assertIn("article 584 du code de commerce", texte)
        self.assertIn("aux associés en application de l'article 585 du code de commerce", texte)
        self.assertIn("arrêtés par le gérant", texte)
        self.client.post(self.url("special"), {"destinataire": "Aux associés", "lieu": "Alger", "date_rapport": "2026-04-20"})
        special = self.rapport(Rapport.Type.SPECIAL)
        self.assertNotIn("583", self.texte(special))
        self.assertIn("conventions visées par les statuts de la société", self.texte(special))
        self.assertTrue(any("800-4" in a for a in redaction.avertissements(special)))

    def texte_langue(self, r, code):
        return "\n".join(f"{s.titre}\n{s.texte}" for s in redaction.sections(r, code))

    def test_rapport_en_arabe_et_en_anglais(self):
        self.parametres(opinion="avec_reserve", nature_modification="anomalies", fondement_modification="Stocks surévalués.")
        r = self.rapport()
        ar = self.texte_langue(r, "ar")
        self.assertIn("الرأي مع التحفظ", ar)
        self.assertIn("مليون وتسعمائة ألف دينار جزائري", ar)
        self.assertIn("مصادقة بتحفظ", ar)
        self.assertIn("الجزء الثاني", ar)
        en = self.texte_langue(r, "en")
        self.assertIn("Qualified opinion", en)
        self.assertIn("except for the effects of the matter", en)
        self.assertIn("DZD 1,900,000.00 (one million nine hundred thousand Algerian dinars)", en)
        self.assertIn("a qualified certification", en)
        page = self.client.get(self.url() + "?langue=ar")
        self.assertContains(page, 'dir="rtl"')
        self.assertContains(page, "إلى الجمعية العامة للمساهمين في SPA Exemple")

    def test_retouches_par_langue(self):
        self.parametres()
        r = self.rapport()
        self.client.post(reverse("rapports:textes", args=[self.mission.pk, "general"]),
                         {"langue": "ar", "texte_irregularites": "نص معدل.", "texte_destinataire": "إلى السادة المساهمين"})
        r.refresh_from_db()
        self.assertEqual(r.textes, {"ar": {"irregularites": "نص معدل.", "destinataire": "إلى السادة المساهمين"}})
        self.assertNotIn("نص معدل.", self.texte(r))
        self.assertEqual(redaction.destinataire(r, __import__("rapports.langues", fromlist=["ar"]).ar), "إلى السادة المساهمين")

    def test_export_word_arabe_rtl(self):
        self.parametres()
        reponse = self.client.get(reverse("rapports:exporter", args=[self.mission.pk, "general", "docx"]) + "?langue=ar")
        self.assertEqual(reponse.status_code, 200)
        self.assertIn("-ar.docx", reponse["Content-Disposition"])
        from docx import Document
        from docx.oxml.ns import qn

        doc = Document(BytesIO(reponse.content))
        self.assertIn("التقرير العام لمحافظ الحسابات", doc.paragraphs[0].text)
        self.assertIsNotNone(doc.paragraphs[2]._p.pPr.find(qn("w:bidi")))
        reponse = self.client.get(reverse("rapports:exporter", args=[self.mission.pk, "special", "docx"]) + "?langue=en")
        self.assertEqual(reponse.status_code, 302)  # rapport spécial sans date : export refusé
