"""Extraction minimale de texte PDF en bibliothèque standard.

Couvre les PDF textuels simples : flux non compressés ou FlateDecode
(zlib), chaînes littérales des opérateurs Tj et tableaux TJ.
Ce n'est pas un parseur PDF complet (voir README, limites) : il suffit
aux documents administratifs générés par les outils courants dont le
texte est en flux décompressables, et il échoue proprement sinon.
"""
import re
import zlib


def extraire_texte_pdf(octets):
    if not octets.startswith(b"%PDF"):
        raise ValueError("fichier PDF invalide : en-tête %PDF absent")
    morceaux = []
    for m in re.finditer(rb"stream\r?\n(.*?)endstream", octets, re.DOTALL):
        brut = m.group(1)
        try:
            contenu = zlib.decompress(brut)
        except zlib.error:
            contenu = brut
        for chaine in re.findall(rb"\((?:[^()\\]|\\.)*\)", contenu):
            texte = chaine[1:-1]
            texte = texte.replace(b"\\(", b"(").replace(b"\\)", b")")
            texte = texte.replace(b"\\\\", b"\\")
            try:
                morceaux.append(texte.decode("utf-8"))
            except UnicodeDecodeError:
                morceaux.append(texte.decode("latin-1"))
    texte = "\n".join(morceaux).strip()
    if not texte:
        raise ValueError("aucun texte extractible dans ce PDF (scan ou format non couvert)")
    return texte
