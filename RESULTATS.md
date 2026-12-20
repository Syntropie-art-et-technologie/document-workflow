# Résultats d'exécution — document-workflow

Exécutions réelles des 18 et 20 décembre 2026 (Python 3.12.3).
La passe du 20 décembre applique la correction du registre : les
dossiers sont uniques par empreinte SHA-256 et les tentatives
d'importation vivent dans un journal séparé.

## Tests unitaires

```
$ python3 -m unittest discover -s tests
Ran 11 tests in 0.176s
OK
```

11 tests : import valide, doublon par empreinte SHA-256 sans second
dossier (tentative journalisée), réimport triple du corpus complet
sans croissance du registre, montants français en centimes exacts,
date absente → alerte, correction journalisée, approbation bloquée
d'un dossier incomplet, export réservé aux dossiers validés, fichier
invalide → erreur contrôlée, import d'un PDF textuel, corpus complet
contre expected-results.json.

## Démonstration sur le corpus (70 documents)

```
$ python3 data/generate_corpus.py
Corpus généré : 70 fichiers

$ python3 cli.py --db demo.db import data/corpus
Import terminé : 66 dossiers créés, 4 doublons signalés, 0 erreurs.

$ python3 cli.py --db demo.db stats
total : 66
par_categorie : candidature 27, convention 9, devis 9,
                facture 13, indetermine 3, rapport 5
avec_alertes : 14
tentatives_import : 70
doublons_signales : 4
```

Les 14 dossiers uniques avec alertes correspondent aux anomalies
contrôlées du corpus : 3 dates manquantes, 3 montants incohérents,
5 références absentes, 3 documents difficiles à classifier
(catégorie « indetermine »). Les 4 doublons du corpus (contenus
répétés sous des noms « -copie ») sont consignés au journal des
tentatives, rattachés au dossier original. Un second import complet
du corpus produit 70 nouvelles tentatives et laisse le registre à
66 dossiers — vérifié par le test de réimport triple.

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
GET  /stats            -> 200, 66 dossiers uniques
POST /import (facture) -> 200, catégorie facture, alertes []
POST /import (PNG)     -> 422 (erreur contrôlée)
```
