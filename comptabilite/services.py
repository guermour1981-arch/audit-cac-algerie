"""Import d'un fichier dans une mission : lecture, enregistrement, puis contrôles."""
from django.db import transaction

from . import lecture
from .liasse import lire_liasse
from .models import CorrespondanceColonnes, Ecriture, Import, LigneBalance, TypeFichier, ValeurLiasse


class CorrespondanceRequise(Exception):
    """Les colonnes n'ont pas pu être reconnues : l'utilisatrice doit les indiquer."""

    def __init__(self, lignes, index, correspondance, message):
        super().__init__(message)
        self.lignes = lignes
        self.index = index
        self.correspondance = correspondance


def _correspondance_memorisee(imp):
    return CorrespondanceColonnes.objects.filter(entite=imp.mission.entite, type_fichier=imp.type_fichier).first()


def preparer_tableau(imp, correspondance=None, ligne_entete=None):
    """Lit le fichier et détermine en-tête + correspondance (fournies, mémorisées ou détectées)."""
    lignes = lecture.lire_lignes(imp.fichier.path, imp.nom_original)
    if correspondance is None:
        memo = _correspondance_memorisee(imp)
        index, detectee = lecture.detecter_entete(lignes, imp.type_fichier)
        if memo and memo.ligne_entete < len(lignes):
            # On reprend la correspondance du client si l'en-tête est à la même place.
            if lecture.normaliser(lignes[memo.ligne_entete]) == lecture.normaliser(lignes[index]):
                return lignes, memo.ligne_entete, {k: int(v) for k, v in memo.correspondance.items()}
        return lignes, index, detectee
    return lignes, int(ligne_entete or 0), {k: int(v) for k, v in correspondance.items() if v not in (None, "")}


def _memoriser(imp, index, corr):
    CorrespondanceColonnes.objects.update_or_create(
        entite=imp.mission.entite, type_fichier=imp.type_fichier,
        defaults={"correspondance": corr, "ligne_entete": index},
    )


@transaction.atomic
def importer_tableau(imp, correspondance=None, ligne_entete=None):
    lignes, index, corr = preparer_tableau(imp, correspondance, ligne_entete)
    try:
        if imp.type_fichier == TypeFichier.BALANCE:
            donnees = lecture.extraire_balance(lignes, index, corr)
        else:
            donnees = lecture.extraire_grand_livre(lignes, index, corr)
    except lecture.ErreurLecture as exc:
        raise CorrespondanceRequise(lignes, index, corr, str(exc)) from exc

    mission = imp.mission
    if imp.type_fichier == TypeFichier.BALANCE:
        mission.balance.all().delete()
        LigneBalance.objects.bulk_create([LigneBalance(mission=mission, source=imp, **d) for d in donnees], batch_size=2000)
    else:
        mission.ecritures.all().delete()
        Ecriture.objects.bulk_create([Ecriture(mission=mission, source=imp, **d) for d in donnees], batch_size=5000)
    _memoriser(imp, index, corr)
    imp.correspondance = {"ligne_entete": index, "colonnes": corr}
    imp.nombre_lignes = len(donnees)
    imp.statut = Import.Statut.REUSSI
    imp.message = f"{len(donnees)} lignes importées."
    imp.save()
    return imp


@transaction.atomic
def importer_liasse(imp):
    valeurs, methode, nb_pages = lire_liasse(imp.fichier.path)
    mission = imp.mission
    mission.liasse.filter(confirme=False).delete()
    deja_confirmes = set(mission.liasse.values_list("poste", flat=True))
    for v in valeurs.values():
        if v.poste in deja_confirmes:
            continue
        ValeurLiasse.objects.create(
            mission=mission, source=imp, poste=v.poste, libelle=v.libelle, montant=v.montant,
            montant_n1=v.montant_n1, page=v.page, methode=v.methode, confiance=v.confiance,
        )
    imp.nombre_lignes = len(valeurs)
    imp.statut = Import.Statut.REUSSI
    lecture_txt = "par OCR" if methode == "ocr" else "dans le texte du PDF"
    imp.message = f"{len(valeurs)} postes lus {lecture_txt} sur {nb_pages} pages. Vérifiez-les avant les contrôles."
    imp.save()
    return imp


def importer(imp, correspondance=None, ligne_entete=None):
    """Point d'entrée : importe le fichier puis relance les contrôles de la mission."""
    from controles.moteur import executer

    try:
        if imp.type_fichier == TypeFichier.LIASSE:
            importer_liasse(imp)
        else:
            importer_tableau(imp, correspondance, ligne_entete)
    except CorrespondanceRequise:
        imp.statut = Import.Statut.A_CORRESPONDRE
        imp.save()
        raise
    except lecture.ErreurLecture as exc:
        imp.statut = Import.Statut.ECHEC
        imp.message = str(exc)
        imp.save()
        raise
    executer(imp.mission)
    return imp
