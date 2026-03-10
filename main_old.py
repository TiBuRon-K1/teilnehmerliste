from typing import Optional

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

from app.database import engine, SessionLocal
from app import models
from app.models import Teilnehmer

app = FastAPI(title="Teilnehmerliste API", version="1.0.0")

# создать таблицы в базе (если их нет)
models.Base.metadata.create_all(bind=engine)


# ---------------- Pydantic схемы ----------------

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
    anrede: str
    vorname: str
    nachname: str
    strasse: str
    hausnummer: str
    plz: str
    ort: str


# ---------------- Root ----------------

@app.get("/")
def root():
    return {"message": "Teilnehmerliste läuft 🚀"}


# ---------------- Alle + Suchen ----------------
# /teilnehmer            -> все
# /teilnehmer?query=xxx  -> поиск по любому полю

@app.get("/teilnehmer")
def alle_teilnehmer(query: Optional[str] = None):
    db = SessionLocal()
    try:
        q = db.query(Teilnehmer)

        if query:
            like = f"%{query.strip()}%"
            # Для SQLite ilike может не работать, поэтому используем like
            q = q.filter(
                (Teilnehmer.anrede.like(like)) |
                (Teilnehmer.vorname.like(like)) |
                (Teilnehmer.nachname.like(like)) |
                (Teilnehmer.strasse.like(like)) |
                (Teilnehmer.hausnummer.like(like)) |
                (Teilnehmer.plz.like(like)) |
                (Teilnehmer.ort.like(like))
            )

        return q.all()
    finally:
        db.close()


# ---------------- Get by ID ----------------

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


# ---------------- Create ----------------

@app.post("/teilnehmer")
def teilnehmer_anlegen(teilnehmer: TeilnehmerCreate):
    db = SessionLocal()
    try:
        exists = db.query(Teilnehmer).filter(Teilnehmer.nk_id == teilnehmer.nk_id).first()
        if exists is not None:
            raise HTTPException(status_code=400, detail="NK-ID already exists")

        neuer = Teilnehmer(**teilnehmer.model_dump())  # pydantic v2
        db.add(neuer)
        db.commit()
        db.refresh(neuer)
        return neuer
    finally:
        db.close()


# ---------------- Update ----------------

@app.put("/teilnehmer/{nk_id}")
def teilnehmer_aktualisieren(nk_id: int, teilnehmer: TeilnehmerUpdate):
    db = SessionLocal()
    try:
        vorhanden = db.query(Teilnehmer).filter(Teilnehmer.nk_id == nk_id).first()
        if vorhanden is None:
            raise HTTPException(status_code=404, detail="Teilnehmer nicht gefunden")

        data = teilnehmer.model_dump()
        for key, value in data.items():
            setattr(vorhanden, key, value)

        db.commit()
        db.refresh(vorhanden)
        return vorhanden
    finally:
        db.close()


# ---------------- Delete ----------------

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