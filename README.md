# Audit CAC Algérie

Application web de commissariat aux comptes en droit algérien (loi 10-01, SCF, NAA).
Utilisatrice unique. Interface en français ; l'arabe (RTL) et l'anglais sont prévus.

## État d'avancement

| Étape | Contenu | État |
|---|---|---|
| 1 | Cahier des charges | fait |
| 2 | Socle et import : cabinet, entités, missions, dossier permanent et annuel (structure CNC), import balance / grand livre Excel ou CSV, lecture de la liasse fiscale PDF, premiers contrôles automatiques | **fait** |
| 3 | Moteur d'audit : seuil de signification et revue analytique **faits** ; feuilles de travail à venir | en cours |
| 4 | Rapports général et spécial (FR / AR / EN, Word et PDF) | à venir |

## Ce que fait la version actuelle

- **Cabinet, entités, missions** : agrément, NIF/NIS/RC, mandat, dates (arrêté, réception des comptes, AG).
- **Dossier de travail** selon la nomenclature CNC (dossier permanent G/J/F/S/C/CO/RC, dossier annuel ARA à ARQ) : dépôt des pièces.
- **Import de la balance et du grand livre** (`.xlsx`, `.xls`, `.csv`) : détection des colonnes, y compris les en-têtes sur deux lignes. Si la détection échoue, un écran permet de choisir les colonnes ; le choix est mémorisé pour le client.
- **Liasse fiscale PDF** : lecture du total actif/passif, capitaux propres, capital, chiffre d'affaires et résultat net. Les montants incertains sont signalés « à confirmer » et peuvent être corrigés à la main.
- **Contrôles automatiques** (relancés après chaque import), chacun justifiable :
  - équilibre de la balance et du grand livre, pièces déséquilibrées ;
  - concordance grand livre / balance, et ouverture N / clôture N-1 (NAA 510) ;
  - comptes en sens anormal, équilibre du bilan reconstitué ;
  - concordance balance / liasse fiscale ;
  - écritures sans pièce, hors période, passées un vendredi ou un samedi, gros montants en fin d'exercice, montants ronds ;
  - capitaux propres inférieurs au quart du capital (article du Code de commerce à confirmer) ;
  - délais : rapport 15 jours avant l'AG, délai de 45 jours ;
  - revue analytique : variations N / N-1 significatives à expliquer (NAA 520).
- **Seuil de signification** (NAA 320, feuille C11) : les cinq bases usuelles (résultat avant impôt, chiffre d'affaires,
  total du bilan, capitaux propres, total des charges) calculées depuis la balance, avec leur fourchette de taux ; une
  base est proposée selon l'entité. Le seuil retenu, le seuil de planification et le seuil des anomalies insignifiantes
  sont enregistrés avec leur justification ; un taux hors fourchette est signalé, et une base qui change après
  réimport de la balance aussi.
- **Revue analytique** (NAA 520, feuille C12) : comparatif N / N-1 par rubrique SCF (bilan et compte de résultat),
  à partir de la balance de la mission N-1 ou, à défaut, des soldes d'ouverture. Une rubrique dont l'écart atteint le
  seuil de planification et dépasse le pourcentage retenu devient une anomalie « Revue analytique » à expliquer.
  Ratios clés N et N-1 : marges, délais clients et fournisseurs, rotation des stocks, liquidité, autonomie, endettement.
  La page s'imprime proprement comme feuille de travail.

## Lancer l'application sur un poste (développement)

Prérequis : Python 3.13.

```bash
python -m venv .venv
source .venv/bin/activate          # Windows : .venv\Scripts\activate
pip install -r requirements.txt
python manage.py migrate
python manage.py createsuperuser   # mot de passe de 12 caractères minimum
python manage.py runserver
```

Puis ouvrir http://127.0.0.1:8000 et se connecter. Commencer par **Cabinet**, puis créer une **entité** et une **mission**.

## Lancer avec Docker (recommandé pour l'usage réel)

```bash
cp .env.example .env               # puis changer la clé secrète et le mot de passe
docker compose up -d --build
docker compose exec app python manage.py createsuperuser
```

L'application écoute sur http://127.0.0.1:8000 (poste local uniquement). La base PostgreSQL et les pièces
déposées sont conservées dans des volumes Docker. L'image contient Tesseract (français et arabe) pour les liasses scannées
et LibreOffice pour la future conversion des rapports en PDF.

Sur un serveur accessible par Internet, mettre `DJANGO_HTTPS=1`, placer l'application derrière un proxy HTTPS
et choisir un hébergement conforme à la loi 18-07 sur les données personnelles.

## Lecture des liasses scannées (OCR)

Hors Docker, installer Tesseract avec les langues française et arabe :

- Debian / Ubuntu : `sudo apt install tesseract-ocr tesseract-ocr-fra tesseract-ocr-ara`
- Windows : installeur UB-Mannheim, en cochant French et Arabic.

Sans Tesseract, une liasse scannée est refusée avec un message, et les postes se saisissent à la main.

## Tests

```bash
python manage.py test
```

Les tests utilisent des fichiers d'exemple fictifs générés à la volée (`comptabilite/tests/exemples.py`).

## Limites connues

- Les traductions arabe et anglaise de l'interface ne sont pas encore compilées.
- Pas encore de double authentification.
- Les références au Code de commerce marquées « à confirmer » doivent être vérifiées sur le texte en vigueur.
