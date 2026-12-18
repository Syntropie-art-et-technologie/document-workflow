"""Classification déterministe par mots-clés pondérés.

Cinq catégories : candidature, convention, facture, devis, rapport.
Un document dont le meilleur score est trop faible ou trop proche du
second est classé « indetermine » et signalé à la validation humaine.
"""
import re
import unicodedata

MOTS_CLES = {
    "candidature": [
        "candidature", "candidat", "discipline", "projet artistique",
        "disponibilite", "lettre de motivation", "portfolio",
    ],
    "convention": [
        "convention", "remuneration", "obligations", "parties",
        "residence", "engagement", "signature",
    ],
    "facture": [
        "facture", "fournisseur", "tva", "montant ht", "montant total ttc",
        "echeance de paiement",
    ],
    "devis": [
        "devis", "materiel", "transport", "scenographie", "quantite",
        "validite du devis", "prestation",
    ],
    "rapport": [
        "rapport d activite", "resultats", "depenses engagees",
        "bilan", "public accueilli", "indicateurs",
    ],
}

SEUIL_MIN = 3
ECART_MIN = 2


def _plier(texte):
    texte = unicodedata.normalize("NFKD", texte.lower())
    return "".join(c for c in texte if not unicodedata.combining(c))


def classifier(texte):
    """Retourne (categorie, scores). categorie vaut 'indetermine' si le
    signal est faible ou ambigu."""
    plat = _plier(texte)
    scores = {}
    for categorie, mots in MOTS_CLES.items():
        score = 0
        for mot in mots:
            score += len(re.findall(re.escape(mot), plat))
        scores[categorie] = score
    trie = sorted(scores.items(), key=lambda kv: -kv[1])
    meilleur, second = trie[0], trie[1]
    if meilleur[1] < SEUIL_MIN or (meilleur[1] - second[1]) < ECART_MIN:
        return "indetermine", scores
    return meilleur[0], scores
