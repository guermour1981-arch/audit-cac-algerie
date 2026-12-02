"""Textes des rapports par langue. Chaque module expose un dictionnaire T de phrases et quelques fonctions.

La logique (quelle phrase, dans quel ordre) est dans redaction.py ; seules les formulations changent ici.
Les textes arabe et anglais sont des traductions de travail, à faire valider par la commissaire aux comptes.
"""
from . import ar, en, fr

LANGUES = {"fr": fr, "ar": ar, "en": en}
NOMS = {"fr": "Français", "ar": "العربية", "en": "English"}


def langue(code):
    return LANGUES.get(code, fr)
