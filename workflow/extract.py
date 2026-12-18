"""Extraction déterministe de champs structurés depuis des documents texte.

Aucune dépendance : expressions régulières, datetime, decimal.
Les montants français sont conservés en centimes (entiers) pour éviter
toute erreur d'arrondi binaire.
"""
import re
from datetime import date

# 1 250,00 € / 1250,00 € / 850 € / 2 400,50 EUR
MONTANT_RE = re.compile(
    r"(\d{1,3}(?:[ \u202f]\d{3})+|\d+)(?:,(\d{2}))?\s*(?:€|EUR)"
)
DATE_FR_RE = re.compile(r"\b(\d{1,2})/(\d{1,2})/(\d{4})\b")
DATE_ISO_RE = re.compile(r"\b(\d{4})-(\d{2})-(\d{2})\b")
MOIS_FR = {
    "janvier": 1, "février": 2, "fevrier": 2, "mars": 3, "avril": 4,
    "mai": 5, "juin": 6, "juillet": 7, "août": 8, "aout": 8,
    "septembre": 9, "octobre": 10, "novembre": 11, "décembre": 12, "decembre": 12,
}
DATE_LONGUE_RE = re.compile(
    r"\b(\d{1,2})\s+(janvier|février|fevrier|mars|avril|mai|juin|juillet|"
    r"août|aout|septembre|octobre|novembre|décembre|decembre)\s+(\d{4})\b",
    re.IGNORECASE,
)
REF_RE = re.compile(r"\b(?:R[ÉE]F|DOS|CAND|CONV|FACT|DEV|RAP)-[A-Z0-9-]+\b", re.IGNORECASE)


def parse_montant_centimes(texte):
    """Retourne le montant en centimes (int) ou None."""
    m = MONTANT_RE.search(texte)
    if not m:
        return None
    entier = m.group(1).replace(" ", "").replace("\u202f", "")
    centimes = int(m.group(2)) if m.group(2) else 0
    return int(entier) * 100 + centimes


def ligne_montant(texte, etiquette):
    """Montant d'une ligne 'Étiquette : 1 250,00 €', en centimes."""
    for ligne in texte.splitlines():
        if etiquette.lower() in ligne.lower() and ":" in ligne:
            valeur = parse_montant_centimes(ligne.split(":", 1)[1])
            if valeur is not None:
                return valeur
    return None


def parse_date(texte):
    """Première date trouvée, normalisée ISO (YYYY-MM-DD), ou None."""
    m = DATE_ISO_RE.search(texte)
    if m:
        try:
            return date(int(m.group(1)), int(m.group(2)), int(m.group(3))).isoformat()
        except ValueError:
            return None
    m = DATE_FR_RE.search(texte)
    if m:
        try:
            return date(int(m.group(3)), int(m.group(2)), int(m.group(1))).isoformat()
        except ValueError:
            return None
    m = DATE_LONGUE_RE.search(texte)
    if m:
        mois = MOIS_FR[m.group(2).lower()]
        try:
            return date(int(m.group(3)), mois, int(m.group(1))).isoformat()
        except ValueError:
            return None
    return None


def champ_ligne(texte, *etiquettes):
    """Valeur d'une ligne 'Étiquette : valeur' (premier libellé qui matche)."""
    for ligne in texte.splitlines():
        if ":" not in ligne:
            continue
        cle, valeur = ligne.split(":", 1)
        if cle.strip().lower() in [e.lower() for e in etiquettes]:
            return valeur.strip()
    return None


def extraire(texte):
    """Extrait les champs communs. Chaque champ garde sa provenance
    (extrait de ligne étiquetée ou du corps du texte)."""
    champs = {}
    champs["nom"] = champ_ligne(texte, "Nom du candidat", "Nom", "Artiste", "Candidat")
    champs["organisme"] = champ_ligne(
        texte, "Organisme", "Fournisseur", "Émetteur", "Emetteur", "Prestataire")
    champs["reference"] = champ_ligne(texte, "Référence", "Reference")
    if not champs["reference"]:
        m = REF_RE.search(texte)
        champs["reference"] = m.group(0).upper() if m else None
    d = champ_ligne(texte, "Date", "Date d'émission", "Date d'emission")
    champs["date"] = parse_date(d) if d else parse_date(texte)
    champs["montant_centimes"] = ligne_montant(texte, "Montant total")
    if champs["montant_centimes"] is None:
        champs["montant_centimes"] = parse_montant_centimes(texte)
    champs["montant_ht_centimes"] = ligne_montant(texte, "Montant HT")
    champs["tva_centimes"] = ligne_montant(texte, "TVA")
    champs["discipline"] = champ_ligne(texte, "Discipline")
    return champs
