# Audit CAC Algérie

Application web de commissariat aux comptes en droit algérien (loi 10-01, SCF, NAA).
Utilisatrice unique. Interface en français ; l'arabe (RTL) et l'anglais sont prévus.

## État d'avancement

| Étape | Contenu | État |
|---|---|---|
| 1 | Cahier des charges | fait |
| 2 | Socle et import : cabinet, entités, missions, dossier permanent et annuel (structure CNC), import balance / grand livre Excel ou CSV, lecture de la liasse fiscale PDF, premiers contrôles automatiques | **fait** |
| 3 | Moteur d'audit : seuil de signification, revue analytique, ratios, feuilles de travail | **fait** |
| 4 | Rapports général et spécial en français, arabe et anglais, Word et PDF | **fait** |
| 5 | Documents de chaque mission : lettre de mission, synthèse des ajustements, lettre à la gouvernance, lettre d'affirmation | **fait** |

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
  - délais : rapport 15 jours avant l'AG, délai de 45 jours.

## Moteur d'audit (étape 3)

- **Seuil de signification** (NAA 320, dossier C11) : les bases possibles (résultat avant impôt, chiffre d'affaires,
  total du bilan, capitaux propres, total des charges) sont calculées depuis la balance avec les fourchettes usuelles.
  La base proposée écarte un résultat déficitaire. On fixe le taux, le seuil d'exécution (50 à 75 %) et le seuil des
  anomalies manifestement insignifiantes (3 à 5 %) ; la justification est obligatoire et une base corrigée à la main reste tracée.
- **Revue analytique N / N-1** (NAA 520) : comparaison compte par compte, regroupée par section du dossier annuel
  (ARB à ARQ), avec la balance de clôture de la mission N-1, ou à défaut les soldes d'ouverture pour le bilan.
  Une variation est « à expliquer » si elle dépasse le seuil d'exécution et le pourcentage choisi (ou si le compte est
  nouveau ou soldé). Chaque variation devient une anomalie à justifier, comme les autres contrôles.
- **Ratios clés** (C12) : marge nette, charges de personnel, autonomie financière, endettement, liquidité générale,
  délais clients et fournisseurs, rotation des stocks, en N et N-1.
- **Feuilles de travail** pour chaque section du dossier annuel : comptes et variations, anomalies de la section, pièces
  déposées, travaux réalisés et conclusion. Une feuille ne peut être terminée sans conclusion ni avec des anomalies ouvertes.

## Rapports (étape 4)

Depuis la page de la mission, rubrique **Rapports** :

- **Rapport général** : partie 1 selon les NAA 700, 701, 705 et 706 (opinion, fondement, paragraphe d'observations,
  questions clés, autre point, responsabilités de la direction et de l'auditeur), partie 2 selon l'arrêté sur le contenu
  des rapports (vérifications spécifiques, irrégularités, informations prévues par les textes).
  Libellés d'opinion de la NAA 705 ; la conclusion précise l'équivalent de l'arrêté (certification sans réserve, avec réserve,
  refus de certifier). Pour les SARL et EURL, la responsabilité de la gérance renvoie à l'article 584 du code de commerce et
  la communication des documents aux associés à l'article 585. Total du bilan et résultat en chiffres et en lettres.
- **Aide au choix de l'opinion** : anomalies non corrigées comparées au seuil de signification, matrice de la NAA 705.
  L'export est refusé si l'opinion est sans réserve alors que des anomalies bloquantes ou supérieures au seuil restent
  ouvertes, si une question clé justifie une réserve (NAA 701 § 12), sans date ou sans identité du cabinet.
- **Rapport spécial** sur les conventions réglementées (article 628 du code de commerce pour les SPA ; pour les SARL et EURL, le code
  ne prévoit pas de régime de conventions réglementées : rapport établi seulement si les statuts le prévoient) : conventions de l'exercice, conventions non autorisées, conventions antérieures poursuivies.
- **Trois langues** : français, arabe (mise en page de droite à gauche, police Noto Naskh Arabic, terminologie de la loi 07-11
  et libellés arabes de la NAA 705) et anglais. Montants en lettres dans chaque langue. Les formulations sont dans
  `rapports/langues/` ; les versions arabe et anglaise sont des traductions de travail à valider. Les éléments saisis
  (description du problème, questions clés, conventions) sont repris tels quels et se traduisent dans les sections.
- Chaque section est rédigée automatiquement et **retouchable** à l'écran, langue par langue. Export **Word** (python-docx) et **PDF**
  (LibreOffice) ; le PDF est archivé au dossier sous RCb (rapport général) ou RCc (autres rapports), avec en-tête,
  pied de page, signature et cachet du cabinet.

À confronter au texte de la NAA 700 (non fourni) : paragraphes « Responsabilités de la direction » et « Responsabilités de
l'auditeur », rédigés selon la formulation usuelle des normes internationales dont les NAA sont la transposition.

## Documents de chaque mission (étape 5)

Depuis la page de la mission, rubrique **Rapports**, ligne « Documents de la mission » (en français) :

- **Lettre de mission** (C04 ; NAA 210, articles 7 et 8 du code de déontologie) : objet et durée du mandat, objectif de
  l'audit, responsabilités du commissaire aux comptes et de la direction, rapports attendus (rapport spécial selon la forme
  juridique), calendrier tiré des dates de la mission, honoraires en chiffres et en lettres, bloc « Lu et approuvé, bon pour
  accord » à faire signer par l'entité.
- **Synthèse des ajustements** : écritures proposées (compte débité, compte crédité, montant), incidence calculée sur le
  résultat avant impôt et sur les capitaux propres, statut (proposé, comptabilisé, refusé), rattachement possible à une
  anomalie. Les ajustements non comptabilisés entrent dans le cumul des anomalies non corrigées comparé au seuil de
  signification, et donc dans l'aide au choix de l'opinion et les blocages du rapport général. Les reclassements sont listés
  à part.
- **Lettre à la gouvernance** (C17) : opinion envisagée et, si elle est modifiée, le problème qui la fonde (NAA 705),
  observations prévues (NAA 706), questions clés (NAA 701), ajustements comptabilisés, anomalies non corrigées avec demande
  de correction, faiblesses du contrôle interne (à compléter), indépendance.
- **Lettre d'affirmation** (C14 ; NAA 580) : sur le papier à en-tête de l'entité, signée par la direction ; datée par défaut
  comme le rapport général, avertissement si elle est postérieure ; anomalies non corrigées listées en annexe.

Les mentions entre crochets sont à compléter ; un avertissement le rappelle tant qu'il en reste. Les PDF sont archivés au
dossier du commissaire aux comptes sous C04, C14 et C17.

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

- Les traductions arabe et anglaise de l'interface (écrans) ne sont pas encore compilées ; les rapports, eux, existent dans les trois langues.
- Pas encore de double authentification.
- Les références au Code de commerce marquées « à confirmer » doivent être vérifiées sur le texte en vigueur.
