"""Service documentaire : import, contrôles, validation humaine, export.

Règles de supervision :
- un dossier portant des alertes non résolues ne peut pas être approuvé ;
- un doublon (même empreinte SHA-256) est signalé dans le journal des
  tentatives d'importation, jamais fusionné en silence, et ne crée
  aucun second dossier : le registre compte les dossiers uniques ;
- l'export administratif ne contient que les dossiers validés par
  un humain.
"""
import csv
import hashlib
import io
import json
import os

from . import classify, extract
from .pdf_text import extraire_texte_pdf

CHAMPS_REQUIS = {
    "candidature": ["nom", "date", "discipline", "reference"],
    "convention": ["organisme", "date", "montant_centimes", "reference"],
    "facture": ["organisme", "date", "montant_centimes", "reference"],
    "devis": ["organisme", "date", "montant_centimes", "reference"],
    "rapport": ["organisme", "date", "reference"],
    "indetermine": ["date"],
}


class ErreurDocument(ValueError):
    """Erreur contrôlée sur un document illisible ou non pris en charge."""


def lire_document(chemin):
    """Retourne le texte d'un .txt/.md/.pdf, ou lève ErreurDocument."""
    ext = os.path.splitext(chemin)[1].lower()
    with open(chemin, "rb") as f:
        octets = f.read()
    if ext == ".pdf":
        try:
            return extraire_texte_pdf(octets)
        except ValueError as e:
            raise ErreurDocument(str(e)) from e
    if ext in (".txt", ".md"):
        try:
            return octets.decode("utf-8")
        except UnicodeDecodeError as e:
            raise ErreurDocument(
                f"fichier {os.path.basename(chemin)} : encodage non UTF-8") from e
    raise ErreurDocument(f"extension non prise en charge : {ext or '(aucune)'}")


def controler(categorie, champs):
    """Alertes de complétude et de cohérence pour un dossier."""
    alertes = []
    for champ in CHAMPS_REQUIS.get(categorie, []):
        if champs.get(champ) in (None, ""):
            alertes.append(f"champ_manquant:{champ}")
    if categorie == "indetermine":
        alertes.append("classification_incertaine")
    ht = champs.get("montant_ht_centimes")
    tva = champs.get("tva_centimes")
    total = champs.get("montant_centimes")
    if ht is not None and total is not None:
        tva_attendue = round(ht * 0.20)
        if tva is not None and abs(tva - tva_attendue) > 1:
            alertes.append("montant_incoherent:tva")
        if abs((ht + (tva if tva is not None else tva_attendue)) - total) > 1:
            alertes.append("montant_incoherent:total")
    return alertes


def importer(store, chemin, acteur="systeme"):
    """Importe un document et crée son dossier. Retourne (dossier, cree).

    Les dossiers sont uniques par empreinte SHA-256 : un fichier déjà
    importé (même empreinte) ne crée aucun second dossier. La tentative
    est enregistrée dans le journal des tentatives d'importation avec
    l'issue « doublon », et la fonction retourne le dossier existant.
    """
    with open(chemin, "rb") as f:
        empreinte = hashlib.sha256(f.read()).hexdigest()
    fichier = os.path.basename(chemin)
    existant = store.par_empreinte(empreinte)
    if existant is not None:
        store.enregistrer_tentative(fichier, empreinte, acteur,
                                    existant["id"], "doublon")
        return existant, False
    texte = lire_document(chemin)
    categorie, _scores = classify.classifier(texte)
    champs = extract.extraire(texte)
    alertes = controler(categorie, champs)
    dossier_id = store.ajouter_dossier(
        fichier, empreinte, categorie, champs, alertes, acteur=acteur)
    store.enregistrer_tentative(fichier, empreinte, acteur, dossier_id,
                                "cree")
    return store.obtenir(dossier_id), True


def approuver(store, dossier_id, acteur):
    dossier = store.obtenir(dossier_id)
    if dossier is None:
        raise ErreurDocument(f"dossier {dossier_id} introuvable")
    if dossier["alertes"]:
        raise ErreurDocument(
            "approbation bloquée : alertes non résolues "
            + ", ".join(dossier["alertes"]))
    store.changer_statut(dossier_id, "valide", acteur)
    return store.obtenir(dossier_id)


def rejeter(store, dossier_id, acteur):
    store.changer_statut(dossier_id, "rejete", acteur)
    return store.obtenir(dossier_id)


def exporter(store, dossier_sortie):
    """Exporte le registre des dossiers validés (CSV + JSON)."""
    os.makedirs(dossier_sortie, exist_ok=True)
    valides = store.valides()
    lignes = []
    for d in valides:
        c = d["champs"]
        lignes.append({
            "id": d["id"], "fichier": d["fichier"],
            "categorie": d["categorie"], "nom": c.get("nom") or "",
            "organisme": c.get("organisme") or "",
            "reference": c.get("reference") or "",
            "date": c.get("date") or "",
            "montant_centimes": c.get("montant_centimes") or "",
            "discipline": c.get("discipline") or "",
        })
    chemin_csv = os.path.join(dossier_sortie, "registre.csv")
    with open(chemin_csv, "w", encoding="utf-8", newline="") as f:
        if lignes:
            w = csv.DictWriter(f, fieldnames=list(lignes[0].keys()))
            w.writeheader()
            w.writerows(lignes)
        else:
            f.write("")
    chemin_json = os.path.join(dossier_sortie, "registre.json")
    with open(chemin_json, "w", encoding="utf-8") as f:
        json.dump(lignes, f, ensure_ascii=False, indent=2)
    return chemin_csv, chemin_json, len(lignes)


def statistiques(store):
    dossiers = store.tous()
    stats = {"total": len(dossiers), "par_categorie": {}, "par_statut": {},
             "avec_alertes": 0}
    for d in dossiers:
        stats["par_categorie"][d["categorie"]] = \
            stats["par_categorie"].get(d["categorie"], 0) + 1
        stats["par_statut"][d["statut"]] = \
            stats["par_statut"].get(d["statut"], 0) + 1
        if d["alertes"]:
            stats["avec_alertes"] += 1
    tentatives = store.tentatives()
    stats["tentatives_import"] = len(tentatives)
    stats["doublons_signales"] = sum(
        1 for t in tentatives if t["issue"] == "doublon")
    return stats
