"""API HTTP optionnelle (FastAPI) de document-workflow.

Le cœur du projet fonctionne sans aucune dépendance ; cette API expose
la file de traitement aux interfaces web.

    pip install -r requirements.txt
    uvicorn api:app --reload
"""
import os
import tempfile

try:
    from fastapi import FastAPI, File, HTTPException, UploadFile
except ImportError as e:  # pragma: no cover
    raise SystemExit(
        "FastAPI n'est pas installé : pip install -r requirements.txt") from e

from workflow import service
from workflow.store import Store

DB = os.environ.get("DOCUMENT_WORKFLOW_DB", "document-workflow.db")
app = FastAPI(title="Syntropie document-workflow")


def _store():
    return Store(DB)


@app.get("/dossiers")
def dossiers():
    store = _store()
    try:
        return store.tous()
    finally:
        store.fermer()


@app.post("/import")
async def importer(fichier: UploadFile = File(...)):
    suffixe = os.path.splitext(fichier.filename)[1]
    contenu = await fichier.read()
    store = _store()
    try:
        with tempfile.NamedTemporaryFile(
                suffix=suffixe, delete=False) as tmp:
            tmp.write(contenu)
            chemin = tmp.name
        try:
            dossier, _ = service.importer(store, chemin)
            dossier["fichier"] = fichier.filename
            return dossier
        except service.ErreurDocument as e:
            raise HTTPException(status_code=422, detail=str(e)) from e
        finally:
            os.unlink(chemin)
    finally:
        store.fermer()


@app.post("/dossiers/{dossier_id}/approve")
def approuver(dossier_id: int, acteur: str = "operateur"):
    store = _store()
    try:
        try:
            return service.approuver(store, dossier_id, acteur)
        except service.ErreurDocument as e:
            raise HTTPException(status_code=409, detail=str(e)) from e
    finally:
        store.fermer()


@app.get("/stats")
def stats():
    store = _store()
    try:
        return service.statistiques(store)
    finally:
        store.fermer()
