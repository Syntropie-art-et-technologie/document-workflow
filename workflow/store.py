"""Persistance SQLite : dossiers, journal des opérations, tentatives.

Les dossiers sont uniques par empreinte SHA-256 : un document déjà
importé ne crée jamais un second dossier. Chaque tentative
d'importation — création comme doublon — est enregistrée dans la
table `tentatives_import`, séparée du registre des dossiers : le
registre compte les dossiers uniques, le journal des tentatives
compte les passages. Chaque modification d'un dossier (correction,
approbation, rejet) est enregistrée dans le journal avec date,
acteur, état précédent et état nouveau : la décision humaine reste
traçable.
"""
import json
import sqlite3
from datetime import datetime, timezone

SCHEMA = """
CREATE TABLE IF NOT EXISTS dossiers (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    fichier TEXT NOT NULL,
    empreinte TEXT NOT NULL,
    categorie TEXT NOT NULL,
    champs TEXT NOT NULL,
    alertes TEXT NOT NULL,
    statut TEXT NOT NULL DEFAULT 'en_attente',
    cree_le TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS journal (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    dossier_id INTEGER NOT NULL REFERENCES dossiers(id),
    horodatage TEXT NOT NULL,
    acteur TEXT NOT NULL,
    action TEXT NOT NULL,
    champ TEXT,
    ancienne_valeur TEXT,
    nouvelle_valeur TEXT
);
CREATE TABLE IF NOT EXISTS tentatives_import (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    horodatage TEXT NOT NULL,
    acteur TEXT NOT NULL,
    fichier TEXT NOT NULL,
    empreinte TEXT NOT NULL,
    dossier_id INTEGER NOT NULL REFERENCES dossiers(id),
    issue TEXT NOT NULL CHECK (issue IN ('cree', 'doublon'))
);
CREATE UNIQUE INDEX IF NOT EXISTS idx_dossiers_empreinte
    ON dossiers (empreinte);
"""


def _maintenant():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class Store:
    def __init__(self, chemin):
        self.db = sqlite3.connect(chemin)
        self.db.row_factory = sqlite3.Row
        self.db.executescript(SCHEMA)
        self.db.commit()

    def fermer(self):
        self.db.close()

    def journaliser(self, dossier_id, acteur, action, champ=None,
                    ancienne=None, nouvelle=None):
        self.db.execute(
            "INSERT INTO journal (dossier_id, horodatage, acteur, action,"
            " champ, ancienne_valeur, nouvelle_valeur) VALUES (?,?,?,?,?,?,?)",
            (dossier_id, _maintenant(), acteur, action, champ,
             None if ancienne is None else str(ancienne),
             None if nouvelle is None else str(nouvelle)))
        self.db.commit()

    def ajouter_dossier(self, fichier, empreinte, categorie, champs, alertes,
                        acteur="systeme"):
        cur = self.db.execute(
            "INSERT INTO dossiers (fichier, empreinte, categorie, champs,"
            " alertes, statut, cree_le) VALUES (?,?,?,?,?,'en_attente',?)",
            (fichier, empreinte, categorie, json.dumps(champs, ensure_ascii=False),
             json.dumps(alertes, ensure_ascii=False), _maintenant()))
        self.db.commit()
        dossier_id = cur.lastrowid
        self.journaliser(dossier_id, acteur, "import", nouvelle=categorie)
        return dossier_id

    def enregistrer_tentative(self, fichier, empreinte, acteur, dossier_id,
                              issue):
        self.db.execute(
            "INSERT INTO tentatives_import (horodatage, acteur, fichier,"
            " empreinte, dossier_id, issue) VALUES (?,?,?,?,?,?)",
            (_maintenant(), acteur, fichier, empreinte, dossier_id, issue))
        self.db.commit()

    def tentatives(self):
        rows = self.db.execute(
            "SELECT * FROM tentatives_import ORDER BY id").fetchall()
        return [dict(r) for r in rows]

    def par_empreinte(self, empreinte):
        row = self.db.execute(
            "SELECT * FROM dossiers WHERE empreinte = ? ORDER BY id LIMIT 1",
            (empreinte,)).fetchone()
        return self._vers_dict(row) if row else None

    def obtenir(self, dossier_id):
        row = self.db.execute(
            "SELECT * FROM dossiers WHERE id = ?", (dossier_id,)).fetchone()
        return self._vers_dict(row) if row else None

    def tous(self):
        rows = self.db.execute("SELECT * FROM dossiers ORDER BY id").fetchall()
        return [self._vers_dict(r) for r in rows]

    def valides(self):
        rows = self.db.execute(
            "SELECT * FROM dossiers WHERE statut = 'valide' ORDER BY id").fetchall()
        return [self._vers_dict(r) for r in rows]

    def corriger(self, dossier_id, champ, valeur, acteur):
        dossier = self.obtenir(dossier_id)
        if dossier is None:
            raise ValueError(f"dossier {dossier_id} introuvable")
        ancienne = dossier["champs"].get(champ)
        champs = dict(dossier["champs"])
        champs[champ] = valeur
        alertes = [a for a in dossier["alertes"]
                   if a != f"champ_manquant:{champ}"]
        self.db.execute(
            "UPDATE dossiers SET champs = ?, alertes = ? WHERE id = ?",
            (json.dumps(champs, ensure_ascii=False),
             json.dumps(alertes, ensure_ascii=False), dossier_id))
        self.db.commit()
        self.journaliser(dossier_id, acteur, "correction", champ=champ,
                         ancienne=ancienne, nouvelle=valeur)

    def changer_statut(self, dossier_id, statut, acteur):
        dossier = self.obtenir(dossier_id)
        if dossier is None:
            raise ValueError(f"dossier {dossier_id} introuvable")
        self.db.execute(
            "UPDATE dossiers SET statut = ? WHERE id = ?",
            (statut, dossier_id))
        self.db.commit()
        self.journaliser(dossier_id, acteur, statut,
                         ancienne=dossier["statut"], nouvelle=statut)

    def journal(self, dossier_id):
        rows = self.db.execute(
            "SELECT * FROM journal WHERE dossier_id = ? ORDER BY id",
            (dossier_id,)).fetchall()
        return [dict(r) for r in rows]

    @staticmethod
    def _vers_dict(row):
        d = dict(row)
        d["champs"] = json.loads(d["champs"])
        d["alertes"] = json.loads(d["alertes"])
        return d
