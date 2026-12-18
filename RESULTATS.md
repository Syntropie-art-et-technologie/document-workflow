# Résultats d'exécution — document-workflow

Exécutions réelles du 18 décembre 2026 (Python 3.12.3).

## Tests unitaires

```
$ python3 -m unittest discover -s tests
Ran 10 tests in 0.061s
OK
```

10 tests : import valide, doublon par empreinte SHA-256, montants
français en centimes exacts, date absente → alerte, correction
journalisée, approbation bloquée d'un dossier incomplet, export
réservé aux dossiers validés, fichier invalide → erreur contrôlée,
import d'un PDF textuel, corpus complet contre expected-results.json.

## Démonstration sur le corpus (70 documents)

```
$ python3 data/generate_corpus.py
Corpus généré : 70 fichiers

$ python3 cli.py --db demo.db import data/corpus
Import terminé : 66 dossiers créés, 4 doublons signalés, 0 erreurs.

$ python3 cli.py --db demo.db stats
total : 70
par_categorie : candidature 28, convention 10, devis 10,
                facture 14, indetermine 3, rapport 5
avec_alertes : 18
```

Les 18 dossiers avec alertes correspondent exactement aux anomalies
contrôlées du corpus : 4 doublons, 3 dates manquantes,
3 montants incohérents, 5 références absentes, 3 documents
difficiles à classifier (catégorie « indetermine »).

## Supervision humaine et export

```
$ python3 cli.py --db demo.db correct 4 date 2027-03-06 --actor marie-demo
dossier 4 corrigé (date = 2027-03-06)
$ python3 cli.py --db demo.db approve 1 --actor marie-demo
dossier 1 approuvé par marie-demo
$ python3 cli.py --db demo.db approve 4 --actor marie-demo
dossier 4 approuvé par marie-demo
$ python3 cli.py --db demo.db export sortie
2 dossiers validés exportés : sortie/registre.csv, sortie/registre.json
```

## API FastAPI (test de fumée, environnement virtuel)

```
GET  /stats            -> 200, 70 dossiers
POST /import (facture) -> 200, catégorie facture, alertes []
POST /import (PNG)     -> 422 (erreur contrôlée)
```
