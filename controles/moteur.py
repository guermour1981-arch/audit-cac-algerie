"""Moteur des contrôles automatiques.

Chaque contrôle reçoit un Contexte et renvoie (résultat, liste d'anomalies).
Une anomalie est identifiée par une clé stable : quand on relance les contrôles,
la justification déjà saisie est conservée, et une anomalie disparue est marquée
« plus relevée » au lieu d'être supprimée (traçabilité).
"""
import datetime as dt
from collections import defaultdict
from dataclasses import dataclass
from decimal import Decimal

from django.db import transaction
from django.utils import timezone

from audit import calculs as calculs_audit
from comptabilite.etats import agreger, correspondance_liasse
from comptabilite.liasse import POSTES
from dossiers.referentiel import section_annuelle_pour_compte

from .models import Anomalie, ExecutionControles

ZERO = Decimal("0")
TOLERANCE = Decimal("1.00")  # écart d'arrondi admis, en dinars


def fmt(montant):
    signe = "-" if montant < 0 else ""
    entier, _, dec = f"{abs(montant):.2f}".partition(".")
    groupes = []
    while entier:
        groupes.insert(0, entier[-3:])
        entier = entier[:-3]
    return f"{signe}{' '.join(groupes)},{dec} DA"


@dataclass
class Contexte:
    mission: object
    balance: list
    ecritures: list
    liasse: dict
    balance_n1: list
    seuil: object = None


def anomalie(controle, cle, famille, gravite, titre, detail="", compte="", montant=None, reference=""):
    return {
        "controle": controle,
        "cle": f"{controle}:{cle}",
        "famille": famille,
        "gravite": gravite,
        "titre": titre,
        "detail": detail,
        "compte": compte,
        "montant": montant,
        "reference": reference,
        "section_dossier": section_annuelle_pour_compte(compte) if compte else "",
    }


# --- Intégrité ----------------------------------------------------------------------------

def balance_equilibree(ctx):
    if not ctx.balance:
        return "non applicable", []
    res = []
    for periode, nom in (("ouverture", "soldes d'ouverture"), ("mouvement", "mouvements"), ("cloture", "soldes de clôture")):
        d = sum(getattr(l, f"{periode}_debit") for l in ctx.balance)
        c = sum(getattr(l, f"{periode}_credit") for l in ctx.balance)
        if abs(d - c) > TOLERANCE:
            res.append(anomalie(
                "BAL_EQUILIBRE", periode, "integrite", "bloquante",
                f"Balance déséquilibrée sur les {nom}",
                f"Total débit {fmt(d)}, total crédit {fmt(c)}, écart {fmt(d - c)}.",
                montant=d - c, reference="SCF – principe de la partie double",
            ))
    return ("conforme" if not res else "écart"), res


def balance_coherente_par_compte(ctx):
    res = []
    for l in ctx.balance:
        attendu = l.solde_ouverture + l.mouvement_debit - l.mouvement_credit
        if abs(attendu - l.solde_cloture) > TOLERANCE:
            res.append(anomalie(
                "BAL_LIGNE", l.compte, "integrite", "importante",
                f"Compte {l.compte} : ouverture + mouvements ≠ clôture",
                f"Ouverture {fmt(l.solde_ouverture)} + mouvements {fmt(l.mouvement_debit - l.mouvement_credit)} "
                f"= {fmt(attendu)}, mais clôture {fmt(l.solde_cloture)} (ligne {l.ligne_source} du fichier).",
                compte=l.compte, montant=attendu - l.solde_cloture,
            ))
    return ("non applicable" if not ctx.balance else "conforme" if not res else "écart"), res


def grand_livre_equilibre(ctx):
    if not ctx.ecritures:
        return "non applicable", []
    res = []
    d = sum(e.debit for e in ctx.ecritures)
    c = sum(e.credit for e in ctx.ecritures)
    if abs(d - c) > TOLERANCE:
        res.append(anomalie(
            "GL_EQUILIBRE", "total", "integrite", "bloquante", "Grand livre déséquilibré",
            f"Total débit {fmt(d)}, total crédit {fmt(c)}, écart {fmt(d - c)}.", montant=d - c,
        ))
    pieces = defaultdict(lambda: [ZERO, ZERO, 0])
    for e in ctx.ecritures:
        if e.piece:
            p = pieces[(e.journal, e.piece)]
            p[0] += e.debit
            p[1] += e.credit
            p[2] += 1
    for (journal, piece), (pd, pc, n) in pieces.items():
        if abs(pd - pc) > TOLERANCE:
            res.append(anomalie(
                "GL_PIECE", f"{journal}/{piece}", "integrite", "importante",
                f"Pièce {piece} (journal {journal or '—'}) déséquilibrée",
                f"{n} lignes, débit {fmt(pd)}, crédit {fmt(pc)}.", montant=pd - pc,
            ))
    return ("conforme" if not res else "écart"), res


def grand_livre_egal_balance(ctx):
    if not ctx.ecritures or not ctx.balance:
        return "non applicable", []
    mouvements = defaultdict(lambda: [ZERO, ZERO])
    for e in ctx.ecritures:
        mouvements[e.compte][0] += e.debit
        mouvements[e.compte][1] += e.credit
    res = []
    comptes_balance = {l.compte: l for l in ctx.balance}
    for compte, l in comptes_balance.items():
        gd, gc = mouvements.pop(compte, (ZERO, ZERO))
        ecart = (gd - gc) - (l.mouvement_debit - l.mouvement_credit)
        if abs(ecart) > TOLERANCE:
            res.append(anomalie(
                "GL_BALANCE", compte, "integrite", "importante",
                f"Compte {compte} : grand livre ≠ balance",
                f"Mouvements nets grand livre {fmt(gd - gc)}, balance {fmt(l.mouvement_debit - l.mouvement_credit)}.",
                compte=compte, montant=ecart,
            ))
    for compte, (gd, gc) in mouvements.items():
        if abs(gd - gc) > TOLERANCE or gd or gc:
            res.append(anomalie(
                "GL_BALANCE", compte, "integrite", "importante",
                f"Compte {compte} mouvementé au grand livre mais absent de la balance",
                f"Débit {fmt(gd)}, crédit {fmt(gc)}.", compte=compte, montant=gd - gc,
            ))
    return ("conforme" if not res else "écart"), res


def ouverture_egale_cloture_n1(ctx):
    if not ctx.balance or not ctx.balance_n1:
        return "non applicable", []
    res = []
    n1 = {l.compte: l.solde_cloture for l in ctx.balance_n1 if l.compte[:1] in "12345"}
    n = {l.compte: l.solde_ouverture for l in ctx.balance if l.compte[:1] in "12345"}
    for compte in sorted(set(n1) | set(n)):
        ecart = n.get(compte, ZERO) - n1.get(compte, ZERO)
        if abs(ecart) > TOLERANCE:
            res.append(anomalie(
                "OUVERTURE_N1", compte, "integrite", "importante",
                f"Compte {compte} : solde d'ouverture N ≠ solde de clôture N-1",
                f"Ouverture N {fmt(n.get(compte, ZERO))}, clôture N-1 {fmt(n1.get(compte, ZERO))}.",
                compte=compte, montant=ecart, reference="NAA 510 – soldes d'ouverture",
            ))
    return ("conforme" if not res else "écart"), res


# --- Cohérence SCF -------------------------------------------------------------------------

SENS_ATTENDU = [
    # (préfixe, sens normal, libellé, gravité si anormal)
    ("101", "credit", "Capital", "importante"),
    ("28", "credit", "Amortissements", "importante"),
    ("29", "credit", "Pertes de valeur sur immobilisations", "importante"),
    ("39", "credit", "Pertes de valeur sur stocks", "importante"),
    ("49", "credit", "Pertes de valeur sur comptes de tiers", "importante"),
    ("53", "debit", "Caisse", "importante"),
    ("3", "debit", "Stocks", "importante"),
    ("411", "debit", "Clients", "info"),
    ("401", "credit", "Fournisseurs", "info"),
    ("421", "credit", "Personnel, rémunérations dues", "info"),
]


def sens_des_comptes(ctx):
    res = []
    for l in ctx.balance:
        s = l.solde_cloture
        if abs(s) <= TOLERANCE:
            continue
        for prefixe, sens, nom, gravite in SENS_ATTENDU:
            if l.compte.startswith(prefixe):
                anormal = (sens == "debit" and s < 0) or (sens == "credit" and s > 0)
                if anormal:
                    res.append(anomalie(
                        "SENS_ANORMAL", l.compte, "coherence", gravite,
                        f"{nom} ({l.compte}) au sens anormal",
                        f"Solde {'débiteur' if s > 0 else 'créditeur'} de {fmt(abs(s))} pour un compte normalement "
                        f"{'débiteur' if sens == 'debit' else 'créditeur'}.",
                        compte=l.compte, montant=s, reference="SCF – plan de comptes",
                    ))
                break
    return ("non applicable" if not ctx.balance else "conforme" if not res else "écart"), res


def bilan_reconstitue_equilibre(ctx):
    if not ctx.balance:
        return "non applicable", []
    a = agreger(ctx.balance)
    ecart = a.total_actif - a.total_passif
    if abs(ecart) > TOLERANCE:
        return "écart", [anomalie(
            "BILAN_EQUILIBRE", "total", "coherence", "bloquante",
            "Bilan reconstitué depuis la balance déséquilibré",
            f"Actif {fmt(a.total_actif)}, passif {fmt(a.total_passif)} (résultat inclus {fmt(a.resultat)}).",
            montant=ecart, reference="Arrêté du 26/07/2008 (présentation des états financiers)",
        )]
    return "conforme", []


# --- Concordance avec la liasse ------------------------------------------------------------

def concordance_liasse(ctx):
    if not ctx.liasse or not ctx.balance:
        return "non applicable", []
    reconstitue = correspondance_liasse(agreger(ctx.balance))
    res = []
    for code, valeur in ctx.liasse.items():
        if valeur.montant is None or code not in reconstitue:
            continue
        ecart = valeur.montant - reconstitue[code]
        if abs(ecart) > TOLERANCE:
            note = "" if valeur.confirme else " Montant de la liasse non encore confirmé à l'écran."
            res.append(anomalie(
                "LIASSE", code, "concordance", "importante",
                f"{POSTES[code][0]} : liasse ≠ balance",
                f"Liasse {fmt(valeur.montant)} (page {valeur.page or '—'}), balance {fmt(reconstitue[code])}, "
                f"écart {fmt(ecart)}.{note}",
                montant=ecart, reference="Concordance liasse fiscale / comptabilité",
            ))
    return ("conforme" if not res else "écart"), res


# --- Analyse du grand livre ----------------------------------------------------------------

def analyse_grand_livre(ctx):
    """Écritures à examiner (NAA 240 – fraude ; NAA 330 – réponses aux risques)."""
    if not ctx.ecritures:
        return "non applicable", []
    res = []
    fin = ctx.mission.exercice_fin
    debut = ctx.mission.exercice_debut
    sans_piece = [e for e in ctx.ecritures if not e.piece]
    if sans_piece:
        total = sum(e.debit for e in sans_piece)
        res.append(anomalie(
            "GL_SANS_PIECE", "global", "grand_livre", "info",
            f"{len(sans_piece)} lignes d'écriture sans numéro de pièce",
            f"Total débit concerné {fmt(total)}. Première ligne : {sans_piece[0].ligne_source} du fichier.",
            montant=total, reference="NAA 240",
        ))
    hors_periode = [e for e in ctx.ecritures if e.date and not (debut <= e.date <= fin)]
    if hors_periode:
        res.append(anomalie(
            "GL_HORS_PERIODE", "global", "grand_livre", "importante",
            f"{len(hors_periode)} écritures datées hors de l'exercice",
            f"Exemple : ligne {hors_periode[0].ligne_source}, datée du {hors_periode[0].date:%d/%m/%Y}.",
            reference="Séparation des exercices",
        ))
    # Week-end algérien : vendredi (4) et samedi (5).
    week_end = [e for e in ctx.ecritures if e.date and e.date.weekday() in (4, 5)]
    if week_end:
        res.append(anomalie(
            "GL_WEEK_END", "global", "grand_livre", "info",
            f"{len(week_end)} lignes passées un vendredi ou un samedi",
            "À rapprocher des habitudes de saisie de l'entité.", reference="NAA 240",
        ))
    fin_exercice = [e for e in ctx.ecritures if e.date and fin - dt.timedelta(days=5) <= e.date <= fin
                    and max(e.debit, e.credit) >= Decimal("1000000")]
    for e in fin_exercice[:50]:
        res.append(anomalie(
            "GL_FIN_EXERCICE", f"{e.journal}/{e.piece}/{e.ligne_source}", "grand_livre", "info",
            f"Écriture importante en fin d'exercice ({e.date:%d/%m/%Y})",
            f"Compte {e.compte}, pièce {e.piece or '—'}, « {e.libelle} ».",
            compte=e.compte, montant=max(e.debit, e.credit), reference="Séparation des exercices ; NAA 240",
        ))
    ronds = [e for e in ctx.ecritures if max(e.debit, e.credit) >= Decimal("1000000")
             and max(e.debit, e.credit) % Decimal("100000") == 0]
    if ronds:
        res.append(anomalie(
            "GL_MONTANTS_RONDS", "global", "grand_livre", "info",
            f"{len(ronds)} lignes d'un montant rond ≥ 1 000 000 DA",
            f"Exemple : ligne {ronds[0].ligne_source}, compte {ronds[0].compte}.", reference="NAA 240",
        ))
    return ("rien à signaler" if not res else "à examiner"), res


# --- Conformité légale ---------------------------------------------------------------------

def capitaux_propres_et_capital(ctx):
    if not ctx.balance:
        return "non applicable", []
    a = agreger(ctx.balance)
    capital = a.capital or (ctx.mission.entite.capital_social or ZERO)
    if capital <= 0:
        return "non applicable", []
    if a.capitaux_propres < capital / 4:
        return "alerte", [anomalie(
            "CP_QUART_CAPITAL", "global", "legal", "importante",
            "Capitaux propres inférieurs au quart du capital social",
            f"Capitaux propres reconstitués {fmt(a.capitaux_propres)}, capital {fmt(capital)}. "
            "Vérifier la consultation des associés prévue par le code de commerce et l'incidence sur la "
            "continuité d'exploitation.",
            montant=a.capitaux_propres, reference="Code de commerce (article à confirmer selon la forme sociale) ; NAA 570",
        )]
    return "conforme", []


def delais_du_rapport(ctx):
    m = ctx.mission
    res = []
    if m.date_assemblee:
        limite = m.date_assemblee - dt.timedelta(days=15)
        res.append(anomalie(
            "DELAI_AG", str(limite), "legal", "info",
            f"Le rapport doit être daté au plus tard le {limite:%d/%m/%Y}",
            f"Assemblée prévue le {m.date_assemblee:%d/%m/%Y} ; rapport au moins 15 jours avant.",
            reference="Décret exécutif n° 11-202 du 26 mai 2011, art. 3",
        ))
    if m.date_reception_comptes:
        limite = m.date_reception_comptes + dt.timedelta(days=45)
        res.append(anomalie(
            "DELAI_45J", str(limite), "legal", "info",
            f"Délai de 45 jours : échéance le {limite:%d/%m/%Y}",
            f"Comptes arrêtés reçus le {m.date_reception_comptes:%d/%m/%Y}.",
            reference="Arrêté fixant le contenu des normes des rapports du CAC, point 1.2.2",
        ))
    if m.date_arrete_comptes and m.date_assemblee and m.date_assemblee - dt.timedelta(days=15) < m.date_arrete_comptes:
        res.append(anomalie(
            "DELAI_IMPOSSIBLE", "global", "legal", "importante",
            "Calendrier intenable : l'arrêté des comptes est trop proche de l'assemblée",
            "Le rapport ne peut être antérieur à l'arrêté des comptes et doit précéder l'AG de 15 jours.",
            reference="Décret exécutif n° 11-202, art. 3",
        ))
    return ("non applicable" if not res else "rappel"), res


# --- Seuil de signification et revue analytique --------------------------------------------

def seuil_fixe(ctx):
    if not ctx.balance:
        return "non applicable", []
    if ctx.seuil is None:
        return "à faire", [anomalie(
            "SEUIL", "absent", "analytique", "importante",
            "Seuil de signification non fixé",
            "Fixer et justifier le seuil de signification avant la revue analytique et les contrôles de comptes.",
            reference="NAA 320 ; dossier CNC C11",
        ) | {"section_dossier": "C11"}]
    return "fixé", []


def revue_analytique(ctx):
    """Variations N / N-1 supérieures au seuil d'exécution (NAA 520). Nécessite un seuil fixé."""
    if not ctx.balance or ctx.seuil is None:
        return "non applicable", []
    s = ctx.seuil
    sections, source_n1 = calculs_audit.revue_analytique(ctx.balance, ctx.balance_n1, s.seuil_execution, s.seuil_variation_pct)
    res = []
    for section in sections:
        for l in section.lignes:
            if not l.significative:
                continue
            pct = l.variation_pct
            pct_txt = f" ({pct:+.1f} %)".replace(".", ",") if pct is not None else ""
            res.append(anomalie(
                "VARIATION", l.compte, "analytique",
                "importante" if abs(l.variation) >= s.seuil_signification else "info",
                f"Variation significative du compte {l.compte}" + (f" – {l.libelle}" if l.libelle else ""),
                f"N {fmt(l.n)}, N-1 {fmt(l.n1)} ({source_n1}), variation {fmt(l.variation)}{pct_txt}. "
                f"Seuil d'exécution {fmt(s.seuil_execution)}. Expliquer la variation et la corroborer par des éléments probants.",
                compte=l.compte, montant=l.variation, reference="NAA 520 – procédures analytiques",
            ))
    return ("rien à signaler" if not res else "à expliquer"), res


CONTROLES = [
    ("Balance équilibrée", balance_equilibree),
    ("Balance cohérente compte par compte", balance_coherente_par_compte),
    ("Grand livre équilibré", grand_livre_equilibre),
    ("Grand livre = balance", grand_livre_egal_balance),
    ("Ouverture N = clôture N-1", ouverture_egale_cloture_n1),
    ("Sens des comptes", sens_des_comptes),
    ("Bilan reconstitué équilibré", bilan_reconstitue_equilibre),
    ("Concordance liasse fiscale", concordance_liasse),
    ("Analyse du grand livre", analyse_grand_livre),
    ("Capitaux propres et capital", capitaux_propres_et_capital),
    ("Délais du rapport", delais_du_rapport),
    ("Seuil de signification", seuil_fixe),
    ("Revue analytique N / N-1", revue_analytique),
]


def _seuil(mission):
    from audit.models import Seuil

    try:
        return mission.seuil
    except Seuil.DoesNotExist:
        return None


def construire_contexte(mission):
    balance_n1 = list(mission.mission_precedente.balance.all()) if mission.mission_precedente_id else []
    return Contexte(
        mission=mission,
        balance=list(mission.balance.all()),
        ecritures=list(mission.ecritures.all()),
        liasse={v.poste: v for v in mission.liasse.all()},
        balance_n1=balance_n1,
        seuil=_seuil(mission),
    )


@transaction.atomic
def executer(mission):
    ctx = construire_contexte(mission)
    resultats, trouvees = [], {}
    for nom, fonction in CONTROLES:
        resultat, anomalies = fonction(ctx)
        resultats.append({"controle": nom, "resultat": resultat, "anomalies": len(anomalies)})
        for a in anomalies:
            trouvees[a["cle"]] = a
    existantes = {a.cle: a for a in mission.anomalies.all()}
    for cle, donnees in trouvees.items():
        if cle in existantes:
            obj = existantes[cle]
            for champ in ("titre", "detail", "montant", "gravite", "reference", "compte", "section_dossier", "famille"):
                setattr(obj, champ, donnees[champ])
            obj.toujours_presente = True
            obj.save()
        else:
            Anomalie.objects.create(mission=mission, **donnees)
    mission.anomalies.exclude(cle__in=trouvees.keys()).update(toujours_presente=False)
    ExecutionControles.objects.create(mission=mission, resultats=resultats)
    return resultats


def marquer_traitee(anomalie_obj, statut, justification, utilisateur):
    anomalie_obj.statut = statut
    anomalie_obj.justification = justification
    anomalie_obj.traite_par = utilisateur
    anomalie_obj.traite_le = timezone.now()
    anomalie_obj.save()
