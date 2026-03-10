from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Optional, List

from .database import SessionLocal, engine
from . import models
from .models import Teilnehmer

from fastapi.staticfiles import StaticFiles
from fastapi.responses import RedirectResponse
from sqlalchemy import cast, String


from fastapi.responses import StreamingResponse
import io
import csv
app = FastAPI (title="Teilnehmerliste API", version="1.0.0")

app.mount("/static", StaticFiles(directory="app/static"), name="static")

@app.get("/")
def root():
    return RedirectResponse(url="/static/index.html")

# создаём таблицы (если их нет)
models.Base.metadata.create_all(bind=engine)


class TeilnehmerCreate(BaseModel):
    nk_id: int
    anrede: str
    vorname: str
    nachname: str
    strasse: str
    hausnummer: str
    plz: str
    ort: str


class TeilnehmerUpdate(BaseModel):
    anrede: Optional[str] = None
    vorname: Optional[str] = None
    nachname: Optional[str] = None
    strasse: Optional[str] = None
    hausnummer: Optional[str] = None
    plz: Optional[str] = None
    ort: Optional[str] = None


@app.get("/")
def root():
    return {"message": "Teilnehmerliste läuft 🚀"}


# ---------- GET alle (+ optional query Suche) ----------
@app.get("/teilnehmer")
def alle_teilnehmer(query: Optional[str] = None):
    db = SessionLocal()
    try:
        q = db.query(Teilnehmer)

        if query:
            like = f"%{query}%"
            q = q.filter(
                Teilnehmer.vorname.ilike(like) |
                Teilnehmer.nachname.ilike(like) |
                Teilnehmer.ort.ilike(like) |
                Teilnehmer.strasse.ilike(like) |
                cast(Teilnehmer.plz, String).ilike(like)
            )

        return q.all()
    finally:
        db.close()

@app.get("/teilnehmer/export/csv")
def teilnehmer_export_csv(query: str | None = None):
    db = SessionLocal()
    try:
        q = db.query(Teilnehmer)

        if query:
            like = f"%{query}%"

            from sqlalchemy import cast, String
            q = q.filter(
                Teilnehmer.anrede.ilike(like) |
                Teilnehmer.vorname.ilike(like) |
                Teilnehmer.nachname.ilike(like) |
                Teilnehmer.strasse.ilike(like) |
                Teilnehmer.hausnummer.ilike(like) |
                cast(Teilnehmer.plz, String).ilike(like) |
                Teilnehmer.ort.ilike(like)
            )

        rows = q.all()

        output = io.StringIO()
        writer = csv.writer(output, delimiter=";")

        # Header
        writer.writerow(["N&K-ID", "Anrede", "Vorname", "Nachname", "Straße", "Hausnummer", "PLZ", "Ort"])

        # Data
        for t in rows:
            writer.writerow([t.nk_id, t.anrede, t.vorname, t.nachname, t.strasse, t.hausnummer, t.plz, t.ort])

        output.seek(0)

        filename = "teilnehmer_export.csv"
        return StreamingResponse(
            output,
            media_type="text/csv; charset=utf-8",
            headers={"Content-Disposition": f'attachment; filename="{filename}"'}
        )
    finally:
        db.close()



@app.get("/teilnehmer/{nk_id}")
def teilnehmer_nach_id(nk_id: int):
    db = SessionLocal()
    try:
        t = db.query(Teilnehmer).filter(Teilnehmer.nk_id == nk_id).first()
        if t is None:
            raise HTTPException(status_code=404, detail="Teilnehmer nicht gefunden")
        return t
    finally:
        db.close()


# ---------- POST anlegen ----------
@app.post("/teilnehmer")
def teilnehmer_anlegen(teilnehmer: TeilnehmerCreate):
    db = SessionLocal()
    try:
        vorhanden = db.query(Teilnehmer).filter(Teilnehmer.nk_id == teilnehmer.nk_id).first()
        if vorhanden:
            raise HTTPException(status_code=400, detail="NK-ID already exists")

        neuer = Teilnehmer(**teilnehmer.model_dump())
        db.add(neuer)
        db.commit()
        db.refresh(neuer)
        return neuer
    finally:
        db.close()


# ---------- PUT aktualisieren ----------
@app.put("/teilnehmer/{nk_id}")
def teilnehmer_aktualisieren(nk_id: int, teilnehmer: TeilnehmerUpdate):
    db = SessionLocal()
    try:
        vorhanden = db.query(Teilnehmer).filter(Teilnehmer.nk_id == nk_id).first()
        if vorhanden is None:
            raise HTTPException(status_code=404, detail="Teilnehmer nicht gefunden")

        data = teilnehmer.model_dump(exclude_unset=True)
        for key, value in data.items():
            setattr(vorhanden, key, value)

        db.commit()
        db.refresh(vorhanden)
        return vorhanden
    finally:
        db.close()


# ---------- DELETE löschen ----------
@app.delete("/teilnehmer/{nk_id}")
def teilnehmer_loeschen(nk_id: int):
    db = SessionLocal()
    try:
        vorhanden = db.query(Teilnehmer).filter(Teilnehmer.nk_id == nk_id).first()
        if vorhanden is None:
            raise HTTPException(status_code=404, detail="Teilnehmer nicht gefunden")

        db.delete(vorhanden)
        db.commit()
        return {"detail": f"Teilnehmer {nk_id} gelöscht"}
    finally:
        db.close()