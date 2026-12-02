import datetime as dt
from decimal import Decimal
from io import BytesIO
from unittest import skipUnless

from django.test import override_settings
from django.urls import reverse

from audit.models import Ajustement, Seuil
from dossiers.models import PieceDossier
from rapports import documents, export, redaction
from rapports.models import Rapport

from .test_rapports import MEDIA, BaseRapports

D = Decimal
T = Rapport.Type


@override_settings(MEDIA_ROOT=MEDIA)
class DocumentsTests(BaseRapports):
    """Lettre de mission, lettre d'affirmation, lettre à la gouvernance et synthèse des ajustements."""

    def ajustement(self, **valeurs):
        donnees = {"mission": self.mission, "libelle": "Provision pour créance douteuse", "compte_debit": "685",
                   "compte_credit": "491", "montant": D("80000")}
        donnees.update(valeurs)
        return Ajustement.objects.create(**donnees)

    def test_incidences(self):
        charge = self.ajustement()
        self.assertEqual(charge.incidence_resultat, D("-80000"))
        self.assertEqual(charge.incidence_capitaux_propres, D("-80000"))
        produit = self.ajustement(compte_debit="411", compte_credit="706", montant=D("5000"))
        self.assertEqual(produit.incidence_resultat, D("5000"))
        bilan = self.ajustement(compte_debit="110", compte_credit="401", montant=D("3000"))
        self.assertEqual(bilan.incidence_resultat, D("0"))
        self.assertEqual(bilan.incidence_capitaux_propres, D("-3000"))
        reclassement = self.ajustement(nature="reclassement", compte_debit="411", compte_credit="419")
        self.assertEqual(reclassement.incidence_capitaux_propres, D("0"))
        self.assertEqual(redaction.montant_retenu(reclassement), D("0"))
        self.assertEqual(redaction.montant_retenu(bilan), D("3000"))

    def test_cumul_face_au_seuil_et_blocage_du_rapport(self):
        Seuil.objects.create(mission=self.mission, base="chiffre_affaires", montant_base=D("10000000"), taux=D("1"),
                             justification="test")
        self.ajustement(montant=D("120000"))
        self.ajustement(libelle="Comptabilisé", montant=D("500000"), statut="comptabilise")
        nc = redaction.anomalies_non_corrigees(self.mission)
        self.assertEqual(len(nc["ajustements"]), 1)
        self.assertEqual(nc["total"], D("120000"))
        self.assertTrue(nc["depasse_seuil"])  # seuil de 100 000
        self.parametres()
        self.assertTrue(any("cumul" in b for b in redaction.blocages(self.rapport(), None)))

    def test_page_synthese_ajout_et_statut(self):
        url = reverse("audit:ajustements", args=[self.mission.pk])
        self.assertEqual(self.client.get(url).status_code, 200)
        reponse = self.client.post(url, {"libelle": "Écart de stock", "nature": "ajustement", "compte_debit": "603",
                                          "compte_credit": "30", "montant": "45000", "statut": "propose"})
        self.assertEqual(reponse.status_code, 302)
        a = Ajustement.objects.get(mission=self.mission)
        self.client.post(reverse("audit:ajustement_statut", args=[self.mission.pk, a.pk]), {"statut": "refuse"})
        a.refresh_from_db()
        self.assertEqual(a.statut, "refuse")
        page = self.client.get(url)
        self.assertContains(page, "Écart de stock")
        self.assertContains(page, "-45\u202f000,00")
        reponse = self.client.post(url, {"libelle": "x", "nature": "ajustement", "compte_debit": "6", "compte_credit": "6",
                                         "montant": "-1", "statut": "propose"})
        self.assertEqual(reponse.status_code, 200)
        self.assertEqual(Ajustement.objects.count(), 1)

    def test_lettre_de_mission(self):
        self.mission.date_designation = dt.date(2025, 6, 30)
        self.mission.mandat_debut, self.mission.mandat_fin = 2025, 2027
        self.mission.save()
        page = self.client.get(self.url("mission"))
        self.assertEqual(page.status_code, 200)
        self.assertNotContains(page, "Langue du rapport")
        r = self.rapport(T.MISSION)
        self.assertEqual(r.destinataire, "Au président-directeur général de SPA Exemple")
        self.client.post(self.url("mission"), {"destinataire": r.destinataire, "lieu": "Alger", "date_rapport": "2025-07-15",
                                               "honoraires": "450000", "signataires_entite": "M. A, président-directeur général"})
        texte = self.texte(self.rapport(T.MISSION))
        self.assertIn("par décision du 30 juin 2025 pour les exercices 2025 à 2027", texte)
        self.assertIn("NAA 210", texte)
        self.assertIn("article 628 du code de commerce", texte)
        self.assertIn("450 000,00 DA hors taxes (quatre cent cinquante mille dinars algériens)", texte)
        self.assertEqual(redaction.blocages(self.rapport(T.MISSION), None)[0][:23], "Renseignez l'identité d")
        reponse = self.client.get(reverse("rapports:exporter", args=[self.mission.pk, "mission", "docx"]))
        self.assertEqual(reponse.status_code, 200)
        self.assertIn("lettre-mission.docx", reponse["Content-Disposition"])
        from docx import Document

        doc = Document(BytesIO(reponse.content))
        corps = "\n".join(p.text for p in doc.paragraphs)
        self.assertIn("Lu et approuvé, bon pour accord", corps)
        self.assertIn("M. A, président-directeur général", corps)
        self.assertIn("Cabinet Exemple", doc.sections[0].header.paragraphs[0].text)

    def test_lettre_de_mission_sarl_sans_article_628(self):
        self.entite.forme_juridique = "SARL"
        self.entite.save()
        self.client.get(self.url("mission"))
        texte = self.texte(self.rapport(T.MISSION))
        self.assertNotIn("628", texte)
        self.assertIn("si les statuts de la société prévoient une procédure", texte)
        self.assertEqual(self.rapport(T.MISSION).destinataire, "Au gérant de SPA Exemple")

    def test_lettre_affirmation(self):
        self.parametres()  # rapport général daté du 20 avril 2026
        self.ajustement(statut="refuse")
        self.client.get(self.url("affirmation"))
        r = self.rapport(T.AFFIRMATION)
        self.assertEqual(r.date_rapport, dt.date(2026, 4, 20))
        self.assertEqual(r.destinataire, "Au commissaire aux comptes, Cabinet Exemple")
        texte = self.texte(r)
        self.assertIn("NAA 580", r.get_type_display() + redaction.titre_rapport(r)[1])
        self.assertIn("1. Provision pour créance douteuse : débit 685, crédit 491, 80 000,00 DA", texte)
        self.assertIn("incidence sur le résultat avant impôt : -80 000,00 DA", texte)
        r.date_rapport = dt.date(2026, 4, 25)
        r.save()
        self.assertTrue(any("NAA 580" in a for a in redaction.avertissements(r)))
        reponse = self.client.get(reverse("rapports:exporter", args=[self.mission.pk, "affirmation", "docx"]))
        from docx import Document

        doc = Document(BytesIO(reponse.content))
        self.assertEqual(doc.sections[0].header.paragraphs[0].text, "SPA Exemple")
        corps = "\n".join(p.text for p in doc.paragraphs)
        self.assertIn("Pour SPA Exemple", corps)
        self.assertIn("Le responsable des finances et de la comptabilité", corps)
        self.assertNotIn("Le commissaire aux comptes\n", corps)

    def test_lettre_gouvernance(self):
        self.parametres(opinion="avec_reserve", nature_modification="anomalies",
                        fondement_modification="Les stocks sont surévalués de 120 000 DA.")
        self.ajustement()
        self.ajustement(libelle="Cut-off", compte_debit="706", compte_credit="419", montant=D("10000"), statut="comptabilise")
        self.client.get(self.url("gouvernance"))
        r = self.rapport(T.GOUVERNANCE)
        self.assertEqual(r.destinataire, "Au conseil d'administration de SPA Exemple")
        texte = self.texte(r)
        self.assertIn("opinion avec réserve (NAA 705)", texte)
        self.assertIn("Les stocks sont surévalués de 120 000 DA.", texte)
        self.assertIn("1 ajustement(s) ont été comptabilisés", texte)
        self.assertIn("Provision pour créance douteuse", texte)
        self.assertTrue(any("crochets" in a for a in redaction.avertissements(r)))

    def test_retouche_lettre(self):
        self.client.get(self.url("gouvernance"))
        self.client.post(reverse("rapports:textes", args=[self.mission.pk, "gouvernance"]),
                         {"texte_controle_interne": "Aucune faiblesse significative relevée.", "langue": "ar"})
        r = self.rapport(T.GOUVERNANCE)
        self.assertEqual(r.textes, {"fr": {"controle_interne": "Aucune faiblesse significative relevée."}})

    @skipUnless(export.soffice(), "LibreOffice absent")
    def test_pdf_archive_en_c14(self):
        self.client.get(self.url("affirmation"))
        Rapport.objects.filter(mission=self.mission, type=T.AFFIRMATION).update(date_rapport=dt.date(2026, 4, 20))
        reponse = self.client.get(reverse("rapports:exporter", args=[self.mission.pk, "affirmation", "pdf"]))
        self.assertEqual(reponse["Content-Type"], "application/pdf")
        piece = PieceDossier.objects.get(mission=self.mission)
        self.assertEqual((piece.dossier, piece.reference), ("CAC", "C14"))

    def test_lettres_sans_alertes_de_procedure(self):
        from controles.models import Anomalie

        Anomalie.objects.create(mission=self.mission, controle="X", cle="x", famille="integrite", gravite="info",
                                titre="Seuil de signification non fixé")
        Anomalie.objects.create(mission=self.mission, controle="Y", cle="y", famille="integrite", gravite="importante",
                                titre="Écart de caisse", montant=D("7000"))
        lignes, _ = __import__("rapports.documents", fromlist=["x"]).liste_non_corrigees(self.mission)
        self.assertEqual(lignes, [f"1. Écart de caisse, {documents.FR.fmt(D('7000'))} DA."])
