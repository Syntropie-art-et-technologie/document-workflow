#!/usr/bin/env python3
"""Interface en ligne de commande de document-workflow.

Exemples :
    python cli.py --db dossiers.db import data/corpus
    python cli.py --db dossiers.db list
    python cli.py --db dossiers.db show 3
    python cli.py --db dossiers.db correct 3 date 2027-04-15 --actor marie
    python cli.py --db dossiers.db approve 3 --actor marie
    python cli.py --db dossiers.db export sortie
    python cli.py --db dossiers.db stats
"""
import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from workflow import service
from workflow.store import Store


def main(argv=None):
    p = argparse.ArgumentParser(prog="document-workflow")
    p.add_argument("--db", default="document-workflow.db")
    sous = p.add_subparsers(dest="cmd", required=True)

    s = sous.add_parser("import")
    s.add_argument("chemin", help="fichier ou dossier de documents")
    s = sous.add_parser("list")
    s = sous.add_parser("show")
    s.add_argument("id", type=int)
    s = sous.add_parser("correct")
    s.add_argument("id", type=int)
    s.add_argument("champ")
    s.add_argument("valeur")
    s.add_argument("--actor", default="operateur")
    s = sous.add_parser("approve")
    s.add_argument("id", type=int)
    s.add_argument("--actor", default="operateur")
    s = sous.add_parser("reject")
    s.add_argument("id", type=int)
    s.add_argument("--actor", default="operateur")
    s = sous.add_parser("export")
    s.add_argument("dossier")
    s = sous.add_parser("stats")

    args = p.parse_args(argv)
    store = Store(args.db)
    try:
        if args.cmd == "import":
            chemins = []
            if os.path.isdir(args.chemin):
                for nom in sorted(os.listdir(args.chemin)):
                    if nom.lower().endswith((".txt", ".md", ".pdf")):
                        chemins.append(os.path.join(args.chemin, nom))
            else:
                chemins = [args.chemin]
            crees = doublons = erreurs = 0
            for chemin in chemins:
                try:
                    dossier, nouveau = service.importer(store, chemin)
                    if nouveau:
                        crees += 1
                    else:
                        doublons += 1
                    print(f"#{dossier['id']} {dossier['fichier']} -> "
                          f"{dossier['categorie']} "
                          f"alertes={dossier['alertes']}")
                except service.ErreurDocument as e:
                    erreurs += 1
                    print(f"ERREUR {chemin} : {e}")
            print(f"Import terminé : {crees} dossiers créés, "
                  f"{doublons} doublons signalés, {erreurs} erreurs.")
        elif args.cmd == "list":
            for d in store.tous():
                print(f"#{d['id']} [{d['statut']}] {d['categorie']:<12} "
                      f"{d['fichier']} alertes={len(d['alertes'])}")
        elif args.cmd == "show":
            d = store.obtenir(args.id)
            if d is None:
                print(f"dossier {args.id} introuvable")
                return 1
            print(json.dumps(d, ensure_ascii=False, indent=2))
            print("Journal :")
            for j in store.journal(args.id):
                print(f"  {j['horodatage']} {j['acteur']} {j['action']} "
                      f"{j['champ'] or ''} {j['ancienne_valeur'] or ''} -> "
                      f"{j['nouvelle_valeur'] or ''}")
        elif args.cmd == "correct":
            valeur = args.valeur
            if args.champ == "montant_centimes":
                valeur = int(valeur)
            store.corriger(args.id, args.champ, valeur, args.actor)
            print(f"dossier {args.id} corrigé ({args.champ} = {valeur})")
        elif args.cmd == "approve":
            try:
                service.approuver(store, args.id, args.actor)
                print(f"dossier {args.id} approuvé par {args.actor}")
            except service.ErreurDocument as e:
                print(str(e))
                return 1
        elif args.cmd == "reject":
            service.rejeter(store, args.id, args.actor)
            print(f"dossier {args.id} rejeté par {args.actor}")
        elif args.cmd == "export":
            csv_p, json_p, n = service.exporter(store, args.dossier)
            print(f"{n} dossiers validés exportés : {csv_p}, {json_p}")
        elif args.cmd == "stats":
            print(json.dumps(service.statistiques(store),
                             ensure_ascii=False, indent=2))
    finally:
        store.fermer()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
