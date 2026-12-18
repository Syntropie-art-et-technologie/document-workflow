#!/usr/bin/env python3
"""Génère le corpus fictif de La Traverse des Brumes (70 documents).

Programme « Matières instables — 2027 ». Le corpus contient des
anomalies contrôlées, listées dans expected-results.json :
4 doublons, 3 dates manquantes, 3 montants incohérents,
5 références absentes, 3 documents difficiles à classifier.
"""
import json
import os

ICI = os.path.dirname(os.path.abspath(__file__))
CORPUS = os.path.join(ICI, "corpus")

NOMS = [
    "Anaïs Perrot", "Karim Belaïd", "Sofia Lindqvist", "Tomás Rivera",
    "Inès Fabre", "Jonas Weber", "Marta Kowalczyk", "Léa Charpentier",
    "Omar Haddad", "Nina Petrova", "Hugo Lambert", "Awa Diallo",
    "Petr Novak", "Clara Fontaine", "Yanis Roche", "Elif Yilmaz",
    "Marc Aubert", "Ruth Kaminsky", "Diego Fuentes", "Sara Benali",
    "Paul Verdier", "Mina Kessler", "Antoine Roche", "Lena Fischer",
    "Ravi Menon", "Chloé Barbier", "Igor Sokolov", "Emma Laurent",
]
DISCIPLINES = [
    "installation sonore", "dessin génératif", "performance",
    "photographie", "sculpture cybernétique", "vidéo expérimentale",
    "art textile", "écriture performative",
]
FOURNISSEURS = [
    "Atelier Verre et Fils", "Studio Lumen SARL", "Transports Alizé",
    "Imprimerie du Centre", "Sono Plus Location", "Bois et Compagnie",
    "Éditions Parallèles", "Câblage Moderne", "Galerie Services",
    "Menuiserie Fabre", "Lumière et Scène", "Papeterie Moderne",
    "Fer et Forme", "Vidéo Conseil",
]


def fmt(centimes):
    euros, cents = divmod(centimes, 100)
    s = f"{euros:,}".replace(",", " ")
    return f"{s},{cents:02d} €"


def candidature(n, sans_date=False, sans_ref=False):
    nom = NOMS[(n - 1) % len(NOMS)]
    lignes = [
        "Candidature — Programme Matières instables 2027",
        "La Traverse des Brumes",
        "",
        f"Nom du candidat : {nom}",
        f"Discipline : {DISCIPLINES[(n - 1) % len(DISCIPLINES)]}",
        f"Projet artistique : Résonances de matière, volet {n}",
        "Disponibilité : mai 2027" if sans_date else
        "Disponibilité : du 3 mai au 28 mai 2027",
    ]
    if not sans_date:
        lignes.append(f"Date : {2 + n:02d}/03/2027")
    if not sans_ref:
        lignes.append(f"Référence : CAND-2027-{n:03d}")
    lignes += [
        "Organisme : La Traverse des Brumes",
        "",
        "Lettre de motivation : je souhaite développer une recherche sur "
        "les matériaux instables et leurs comportements sonores.",
        "Portfolio : sélection de travaux 2023-2026 jointe à ce dossier.",
    ]
    return "\n".join(lignes) + "\n"


def convention(n, sans_ref=False):
    nom = NOMS[(n + 4) % len(NOMS)]
    montant = 180000 + n * 7500
    lignes = [
        "Convention de résidence — La Traverse des Brumes",
        "",
        "Organisme : La Traverse des Brumes",
        f"Artiste : {nom}",
    ]
    if not sans_ref:
        lignes.append(f"Référence : CONV-2027-{n:03d}")
    lignes += [
        f"Date : {5 + n:02d}/02/2027",
        f"Montant total : {fmt(montant)}",
        "",
        "Les parties conviennent des obligations suivantes : l'artiste "
        "réalise une résidence de production de quatre semaines ; "
        "l'organisme verse la rémunération convenue en deux échéances. "
        "Le présent engagement prend effet à la signature des parties.",
    ]
    return "\n".join(lignes) + "\n"


def facture(n, incoherente=False, sans_ref=False):
    fournisseur = FOURNISSEURS[(n - 1) % len(FOURNISSEURS)]
    ht = 45000 + n * 13750
    tva = round(ht * 0.20)
    ttc = ht + tva + (5000 if incoherente else 0)
    lignes = [
        "Facture",
        "",
        f"Fournisseur : {fournisseur}",
    ]
    if not sans_ref:
        lignes.append(f"Référence : FACT-2027-{n:03d}")
    lignes += [
        f"Date d'émission : {3 + n:02d}/04/2027",
        f"Montant HT : {fmt(ht)}",
        f"TVA (20 %) : {fmt(tva)}",
        f"Montant total TTC : {fmt(ttc)}",
        "Échéance de paiement : 30 jours",
    ]
    return "\n".join(lignes) + "\n"


def devis(n, sans_date=False, sans_ref=False):
    fournisseur = FOURNISSEURS[(n + 2) % len(FOURNISSEURS)]
    montant = 62000 + n * 9150
    lignes = [
        "Devis",
        "",
        f"Prestataire : {fournisseur}",
    ]
    if not sans_ref:
        lignes.append(f"Référence : DEV-2027-{n:03d}")
    if not sans_date:
        lignes.append(f"Date : {8 + n:02d}/01/2027")
    lignes += [
        f"Montant total : {fmt(montant)}",
        "",
        "Matériel : projecteurs, câbles et structures modulaires. "
        "Quantité : 12 unités. Transport : livraison sur site incluse. "
        "Scénographie : montage et démontage par nos équipes. "
        "Validité du devis : 60 jours. Prestation détaillée sur demande.",
    ]
    return "\n".join(lignes) + "\n"


def rapport(n, sans_date=False, sans_ref=False):
    lignes = [
        f"Rapport d'activité — Matières instables, trimestre {n}",
        "",
        "Organisme : La Traverse des Brumes",
    ]
    if not sans_ref:
        lignes.append(f"Référence : RAP-2027-{n:03d}")
    if not sans_date:
        lignes.append(f"Date : 30/0{n + 2}/2027")
    lignes += [
        "",
        "Résultats : les ateliers ont réuni les publics prévus et les "
        "résidences se sont déroulées selon le calendrier. Dépenses "
        "engagées : conformes à l'enveloppe votée. Public accueilli : "
        "en progression sur la période. Indicateurs : taux de "
        "remplissage et nombre de médiations suivis chaque semaine. "
        "Bilan : la saison confirme la solidité du programme.",
    ]
    return "\n".join(lignes) + "\n"


def note(n):
    return (
        f"Note interne — point d'étape {n}\n"
        "\n"
        "Organisme : La Traverse des Brumes\n"
        f"Date : 1{n}/05/2027\n"
        "\n"
        "Le devis évoqué mardi reste à comparer avec la facture reçue ; "
        "le bilan du trimestre et la prestation de transport seront "
        "repris dans le prochain point, avec les résultats du rapport "
        "d'activité en préparation.\n"
    )


def main():
    os.makedirs(CORPUS, exist_ok=True)
    for ancien in os.listdir(CORPUS):
        os.remove(os.path.join(CORPUS, ancien))
    attendus = {
        "total_fichiers": 70,
        "contenus_uniques": 66,
        "anomalies": {
            "doublons": [],
            "dates_manquantes": [],
            "montants_incoherents": [],
            "references_absentes": [],
            "difficiles_a_classifier": [],
        },
    }

    def ecrire(nom, contenu):
        with open(os.path.join(CORPUS, nom), "w", encoding="utf-8") as f:
            f.write(contenu)

    # Candidatures : 27 uniques + 1 copie
    for n in range(1, 28):
        sans_date = n == 4
        sans_ref = n == 11
        ecrire(f"cand-{n:02d}.txt",
               candidature(n, sans_date=sans_date, sans_ref=sans_ref))
        if sans_date:
            attendus["anomalies"]["dates_manquantes"].append(f"cand-{n:02d}.txt")
        if sans_ref:
            attendus["anomalies"]["references_absentes"].append(f"cand-{n:02d}.txt")
    ecrire("cand-05b-copie.txt", candidature(5))
    attendus["anomalies"]["doublons"].append("cand-05b-copie.txt")

    # Conventions : 9 uniques + 1 copie
    for n in range(1, 10):
        sans_ref = n == 5
        ecrire(f"conv-{n:02d}.txt", convention(n, sans_ref=sans_ref))
        if sans_ref:
            attendus["anomalies"]["references_absentes"].append(f"conv-{n:02d}.txt")
    ecrire("conv-03b-copie.txt", convention(3))
    attendus["anomalies"]["doublons"].append("conv-03b-copie.txt")

    # Factures : 13 uniques + 1 copie
    for n in range(1, 14):
        incoherente = n in (2, 5, 12)
        sans_ref = n == 9
        ecrire(f"fact-{n:02d}.txt",
               facture(n, incoherente=incoherente, sans_ref=sans_ref))
        if incoherente:
            attendus["anomalies"]["montants_incoherents"].append(f"fact-{n:02d}.txt")
        if sans_ref:
            attendus["anomalies"]["references_absentes"].append(f"fact-{n:02d}.txt")
    ecrire("fact-07b-copie.txt", facture(7))
    attendus["anomalies"]["doublons"].append("fact-07b-copie.txt")

    # Devis : 9 uniques + 1 copie
    for n in range(1, 10):
        sans_date = n == 6
        sans_ref = n == 3
        ecrire(f"dev-{n:02d}.txt",
               devis(n, sans_date=sans_date, sans_ref=sans_ref))
        if sans_date:
            attendus["anomalies"]["dates_manquantes"].append(f"dev-{n:02d}.txt")
        if sans_ref:
            attendus["anomalies"]["references_absentes"].append(f"dev-{n:02d}.txt")
    ecrire("dev-02b-copie.txt", devis(2))
    attendus["anomalies"]["doublons"].append("dev-02b-copie.txt")

    # Rapports : 5
    for n in range(1, 6):
        sans_date = n == 2
        sans_ref = n == 4
        ecrire(f"rap-{n:02d}.txt",
               rapport(n, sans_date=sans_date, sans_ref=sans_ref))
        if sans_date:
            attendus["anomalies"]["dates_manquantes"].append(f"rap-{n:02d}.txt")
        if sans_ref:
            attendus["anomalies"]["references_absentes"].append(f"rap-{n:02d}.txt")

    # Notes difficiles à classifier : 3
    for n in range(1, 4):
        ecrire(f"note-{n:02d}.txt", note(n))
        attendus["anomalies"]["difficiles_a_classifier"].append(f"note-{n:02d}.txt")

    with open(os.path.join(ICI, "expected-results.json"), "w",
              encoding="utf-8") as f:
        json.dump(attendus, f, ensure_ascii=False, indent=2)
    print(f"Corpus généré : {len(os.listdir(CORPUS))} fichiers dans {CORPUS}")


if __name__ == "__main__":
    main()
