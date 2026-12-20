# document-workflow — le traitement documentaire sous supervision humaine

*Un projet du laboratoire public de [Syntropie](https://syntropie.netlify.app), agence de production et d'ingénierie culturelle — Paris.*
*Contact : syntropie.art@gmail.com · GitHub : [Syntropie-art-et-technologie](https://github.com/Syntropie-art-et-technologie)*

---

## Français

### Ce que démontre ce projet

La demande systémique n° 1 du classement Syntropie 2027 — **automatisation documentaire et des processus métiers** (95/100) : transformer des documents administratifs hétérogènes (candidatures, conventions, factures, devis, rapports) en dossiers structurés, vérifiables et prêts à être traités, **avec validation humaine des opérations sensibles**.

Il prolonge l'agent documentaire du laboratoire : l'agent existant *répond* aux questions sur les documents ; document-workflow *organise leur traitement* — classification, extraction, contrôles, corrections, approbations et export du registre.

### Fonctionnalités

1. **Importation documentaire** — fichiers TXT, Markdown et PDF textuels, en lot ou à l'unité.
2. **Classification** déterministe par mots-clés pondérés : candidature, convention, facture, devis, rapport — ou « indetermine » quand le signal est faible ou ambigu.
3. **Extraction structurée** — noms, organismes, dates (normalisées ISO), montants (en centimes entiers, sans erreur d'arrondi), références, disciplines, avec provenance par lignes étiquetées.
4. **Contrôle de complétude** — champs manquants par catégorie, montants incohérents (HT + TVA ≠ TTC), doublons par empreinte SHA-256.
5. **Validation humaine** — correction, approbation ou rejet par un acteur nommé ; l'approbation d'un dossier portant des alertes non résolues est **bloquée**.
6. **Journal des opérations** — chaque correction et changement de statut est enregistré avec date, acteur, ancienne et nouvelle valeur ; chaque tentative d'importation (création ou doublon) est enregistrée dans un journal séparé, le registre ne comptant que les dossiers uniques par empreinte.
7. **Export administratif** — registre CSV et JSON des seuls dossiers validés.

### Architecture

```
document-workflow/
├── workflow/
│   ├── extract.py   # extraction déterministe (re, datetime, decimal)
│   ├── classify.py  # classification par mots-clés pondérés
│   ├── pdf_text.py  # extraction PDF minimale (zlib, bibliothèque standard)
│   ├── store.py     # persistance SQLite : dossiers + journal
│   └── service.py   # import, contrôles, validation, export
├── cli.py           # file de traitement en ligne de commande
├── api.py           # API HTTP optionnelle (FastAPI)
├── data/
│   ├── generate_corpus.py   # corpus fictif de La Traverse des Brumes
│   ├── corpus/              # 70 documents d'exemple
│   └── expected-results.json
├── tests/           # 10 tests unitaires (unittest)
└── RESULTATS.md     # sorties réelles des démonstrations et des tests
```

### Utilisation

Le cœur fonctionne sans aucune dépendance (Python 3.10+, bibliothèque standard) :

```bash
python data/generate_corpus.py
python cli.py --db demo.db import data/corpus
python cli.py --db demo.db stats
python cli.py --db demo.db show 4
python cli.py --db demo.db correct 4 date 2027-03-06 --actor marie
python cli.py --db demo.db approve 4 --actor marie
python cli.py --db demo.db export sortie
python -m unittest discover -s tests
```

Le corpus d'exemple est celui de **La Traverse des Brumes**, institution culturelle fictive : 70 documents du programme de résidences « Matières instables — 2027 », avec des anomalies contrôlées (4 doublons, 3 dates manquantes, 3 montants incohérents, 5 références absentes, 3 documents difficiles à classifier) décrites dans `data/expected-results.json`. Résultat de la démonstration : 70 documents traités, 66 dossiers uniques au registre, 14 avec alertes, et 4 tentatives en doublon consignées au journal des tentatives d'importation — exactement les anomalies prévues. Réimporter le corpus entier laisse le registre à 66 dossiers : chaque tentative supplémentaire s'ajoute au journal, jamais au registre.

API HTTP optionnelle :

```bash
pip install -r requirements.txt
uvicorn api:app --reload
```

### Écarts par rapport à la spécification initiale

- Le corpus d'exemple est livré en **TXT** ; la prise en charge des PDF textuels est réelle mais assurée par un extracteur minimal en bibliothèque standard (flux FlateDecode et chaînes littérales) plutôt que par pypdf : les PDF produits par des générateurs exotiques ou les scans ne sont pas couverts.
- Le test « fichier invalide » de la spécification est exercé à la fois sur le cœur (erreur contrôlée) et sur l'API (réponse 422 via TestClient).
- L'arborescence du dépôt a été construite localement : la spécification d'origine ne la fournissait pas.

### Limites

Le démonstrateur traite les documents dont le texte est déjà exploitable ; les manuscrits et scans complexes demandent une extension OCR. Les extractions restent à vérifier selon la sensibilité des dossiers, la validation administrative finale appartient à une personne habilitée, et le projet ne constitue aucune certification comptable ou fiscale.

### Applications commerciales

C'est le socle de l'offre **Syntropie Flux** : traitement des dossiers de candidature, extraction des conventions et contrats, classement des pièces, génération de registres d'activité — l'indicateur suivi est le temps de traitement d'un dossier. Les budgets de la spécification d'origine sont des estimations à vérifier ; parlons de votre processus : syntropie.art@gmail.com.

---

## English

### What this project demonstrates

Systemic demand #1 in Syntropie's 2027 ranking — **document and business-process automation** (95/100): turning heterogeneous administrative documents (applications, agreements, invoices, quotes, reports) into structured, verifiable case files, **with human validation of sensitive operations**.

### Features

Batch import (TXT, Markdown, text PDFs); deterministic keyword classification (application, agreement, invoice, quote, report — or "undetermined"); structured extraction (names, organizations, ISO dates, amounts in integer cents, references); completeness checks (missing fields, inconsistent VAT totals, SHA-256 duplicates); human correction, approval and rejection with a full operation journal — approval of a file with unresolved alerts is blocked; CSV/JSON export of validated files only.

### Usage

The core runs on the Python standard library alone (Python 3.10+):

```bash
python data/generate_corpus.py
python cli.py --db demo.db import data/corpus
python cli.py --db demo.db stats
python -m unittest discover -s tests   # 10 tests, all passing
```

The sample corpus belongs to **La Traverse des Brumes**, a fictional cultural institution: 70 documents with controlled anomalies (4 duplicates, 3 missing dates, 3 inconsistent amounts, 5 missing references, 3 hard-to-classify documents) — the demo flags exactly those 18 files. An optional FastAPI layer (`api.py`) exposes the processing queue over HTTP. See `RESULTATS.md` for the actual outputs.

### Limitations and deviations

Sample documents ship as TXT; text-PDF support is provided by a minimal standard-library extractor (FlateDecode streams and literal strings) instead of pypdf, so exotic PDFs and scans are out of scope. Handwriting and complex scans would require an OCR extension. Final administrative validation always belongs to an authorized human; this demonstrator is not an accounting or tax certification.

### Commercial applications

This is the foundation of the **Syntropie Flux** offer: application-file processing, contract and agreement extraction, document filing, activity registers — measured by processing time per file. Contact: syntropie.art@gmail.com · https://syntropie.netlify.app
