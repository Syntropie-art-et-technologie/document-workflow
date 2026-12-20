"""Tests minimaux de document-workflow (spec §2.6).

Couverture : import valide, doublon par empreinte (aucun second
dossier créé, tentative journalisée), réimport triple du corpus
complet sans croissance du registre, montant français en centimes
exacts, date absente, correction journalisée, approbation bloquée
d'un dossier incomplet, export limité aux dossiers validés, fichier
invalide en erreur contrôlée, import PDF textuel, et contrôle du
corpus complet contre expected-results.json.
"""
import json
import os
import sys
import tempfile
import unittest
import zlib

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from workflow import extract, service
from workflow.store import Store

ICI = os.path.dirname(os.path.abspath(__file__))
CORPUS = os.path.join(ICI, "..", "data", "corpus")
ATTENDUS = os.path.join(ICI, "..", "data", "expected-results.json")

FACTURE_OK = """Facture

Fournisseur : Atelier Verre et Fils
Référence : FACT-2027-900
Date d'émission : 12/04/2027
Montant HT : 1 000,00 €
TVA (20 %) : 200,00 €
Montant total TTC : 1 200,00 €
Échéance de paiement : 30 jours
"""


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.store = Store(os.path.join(self.tmp.name, "test.db"))

    def tearDown(self):
        self.store.fermer()
        self.tmp.cleanup()

    def ecrire(self, nom, contenu, mode="w"):
        chemin = os.path.join(self.tmp.name, nom)
        with open(chemin, mode, encoding=None if mode == "wb" else "utf-8") as f:
            f.write(contenu)
        return chemin


class TestImport(Base):
    def test_import_fichier_valide(self):
        chemin = self.ecrire("facture.txt", FACTURE_OK)
        dossier, nouveau = service.importer(self.store, chemin)
        self.assertTrue(nouveau)
        self.assertEqual(dossier["categorie"], "facture")
        self.assertEqual(dossier["alertes"], [])
        self.assertEqual(dossier["champs"]["montant_centimes"], 120000)

    def test_import_meme_fichier_deux_fois(self):
        chemin = self.ecrire("facture.txt", FACTURE_OK)
        premier, _ = service.importer(self.store, chemin)
        dossier, nouveau = service.importer(self.store, chemin)
        self.assertFalse(nouveau)
        # Aucun second dossier : le registre compte les dossiers uniques.
        self.assertEqual(dossier["id"], premier["id"])
        self.assertEqual(len(self.store.tous()), 1)
        # La tentative est journalisée comme doublon du dossier existant.
        tentatives = self.store.tentatives()
        self.assertEqual(len(tentatives), 2)
        self.assertEqual(tentatives[0]["issue"], "cree")
        self.assertEqual(tentatives[1]["issue"], "doublon")
        self.assertEqual(tentatives[1]["dossier_id"], premier["id"])

    def test_montant_francais_centimes_exacts(self):
        self.assertEqual(extract.parse_montant_centimes("1 250,00 €"), 125000)
        self.assertEqual(extract.parse_montant_centimes("850 €"), 85000)
        self.assertEqual(extract.parse_montant_centimes("0,99 €"), 99)

    def test_date_absente_cree_alerte(self):
        contenu = FACTURE_OK.replace("Date d'émission : 12/04/2027\n", "")
        chemin = self.ecrire("facture-sans-date.txt", contenu)
        dossier, _ = service.importer(self.store, chemin)
        self.assertIn("champ_manquant:date", dossier["alertes"])

    def test_fichier_invalide_erreur_controlee(self):
        chemin = self.ecrire("archive.xyz", "contenu quelconque")
        with self.assertRaises(service.ErreurDocument):
            service.importer(self.store, chemin)
        chemin2 = self.ecrire("binaire.txt",
                              b"\xff\xfe\x00\x01\x02", mode="wb")
        with self.assertRaises(service.ErreurDocument):
            service.importer(self.store, chemin2)

    def test_import_pdf_textuel(self):
        flux = b"BT (Facture) Tj (Fournisseur : Atelier Test) Tj ET"
        objet = b"<< /Length " + str(len(flux)).encode() + b" >>\nstream\n" \
            + flux + b"\nendstream"
        pdf = (b"%PDF-1.4\n1 0 obj\n" + objet +
               b"\nendobj\ntrailer\n<< /Root 1 0 R >>\n%%EOF\n")
        chemin = self.ecrire("doc.pdf", pdf, mode="wb")
        texte = service.lire_document(chemin)
        self.assertIn("Facture", texte)


class TestValidation(Base):
    def test_correction_journalisee(self):
        chemin = self.ecrire("facture.txt",
                             FACTURE_OK.replace("12/04/2027", ""))
        # retirer la date rend le dossier incomplet
        dossier, _ = service.importer(self.store, chemin)
        self.store.corriger(dossier["id"], "date", "2027-04-12", "marie")
        journal = self.store.journal(dossier["id"])
        corrections = [j for j in journal if j["action"] == "correction"]
        self.assertEqual(len(corrections), 1)
        self.assertEqual(corrections[0]["acteur"], "marie")
        self.assertEqual(corrections[0]["nouvelle_valeur"], "2027-04-12")
        dossier2 = self.store.obtenir(dossier["id"])
        self.assertNotIn("champ_manquant:date", dossier2["alertes"])

    def test_approbation_dossier_incomplet_bloquee(self):
        contenu = FACTURE_OK.replace("Référence : FACT-2027-900\n", "")
        chemin = self.ecrire("facture-incomplete.txt", contenu)
        dossier, _ = service.importer(self.store, chemin)
        self.assertIn("champ_manquant:reference", dossier["alertes"])
        with self.assertRaises(service.ErreurDocument):
            service.approuver(self.store, dossier["id"], "marie")

    def test_export_reserve_aux_valides(self):
        chemin = self.ecrire("facture.txt", FACTURE_OK)
        dossier, _ = service.importer(self.store, chemin)
        service.approuver(self.store, dossier["id"], "marie")
        chemin2 = self.ecrire("facture2.txt",
                              FACTURE_OK.replace("FACT-2027-900",
                                                 "FACT-2027-901"))
        service.importer(self.store, chemin2)  # reste en attente
        sortie = os.path.join(self.tmp.name, "export")
        _, _, n = service.exporter(self.store, sortie)
        self.assertEqual(n, 1)
        with open(os.path.join(sortie, "registre.json"),
                  encoding="utf-8") as f:
            lignes = json.load(f)
        self.assertEqual([l["id"] for l in lignes], [dossier["id"]])


class TestCorpus(unittest.TestCase):
    def test_corpus_conforme_aux_attendus(self):
        with open(ATTENDUS, encoding="utf-8") as f:
            attendus = json.load(f)
        tmp = tempfile.TemporaryDirectory()
        store = Store(os.path.join(tmp.name, "corpus.db"))
        try:
            fichiers = sorted(os.listdir(CORPUS))
            self.assertEqual(len(fichiers), attendus["total_fichiers"])
            for nom in fichiers:
                service.importer(store, os.path.join(CORPUS, nom))
            dossiers = store.tous()
            # Le registre compte les dossiers uniques : 70 fichiers,
            # 66 contenus distincts, 4 tentatives en doublon.
            self.assertEqual(len(dossiers), attendus["contenus_uniques"])
            par_fichier = {d["fichier"]: d for d in dossiers}
            an = attendus["anomalies"]
            tentatives = {t["fichier"]: t for t in store.tentatives()}
            self.assertEqual(len(tentatives), attendus["total_fichiers"])
            for nom in an["doublons"]:
                self.assertEqual(tentatives[nom]["issue"], "doublon", nom)
                original = nom.replace("b-copie", "")
                self.assertEqual(tentatives[nom]["dossier_id"],
                                 par_fichier[original]["id"], nom)
            for nom in an["dates_manquantes"]:
                self.assertIn("champ_manquant:date",
                              par_fichier[nom]["alertes"], nom)
            for nom in an["montants_incoherents"]:
                self.assertTrue(
                    any(a.startswith("montant_incoherent")
                        for a in par_fichier[nom]["alertes"]), nom)
            for nom in an["references_absentes"]:
                self.assertIn("champ_manquant:reference",
                              par_fichier[nom]["alertes"], nom)
            for nom in an["difficiles_a_classifier"]:
                self.assertEqual(par_fichier[nom]["categorie"],
                                 "indetermine", nom)
            stats = service.statistiques(store)
            self.assertEqual(stats["total"], attendus["contenus_uniques"])
            self.assertEqual(stats["tentatives_import"],
                             attendus["total_fichiers"])
            self.assertEqual(stats["doublons_signales"],
                             len(an["doublons"]))
        finally:
            store.fermer()
            tmp.cleanup()

    def test_reimport_triple_du_corpus_sans_croissance(self):
        with open(ATTENDUS, encoding="utf-8") as f:
            attendus = json.load(f)
        tmp = tempfile.TemporaryDirectory()
        store = Store(os.path.join(tmp.name, "corpus.db"))
        try:
            fichiers = sorted(os.listdir(CORPUS))
            for _ in range(3):
                for nom in fichiers:
                    service.importer(store, os.path.join(CORPUS, nom))
            self.assertEqual(len(store.tous()),
                             attendus["contenus_uniques"])
            stats = service.statistiques(store)
            self.assertEqual(stats["tentatives_import"],
                             3 * attendus["total_fichiers"])
            self.assertEqual(
                stats["doublons_signales"],
                3 * attendus["total_fichiers"] - attendus["contenus_uniques"])
        finally:
            store.fermer()
            tmp.cleanup()


if __name__ == "__main__":
    unittest.main()
