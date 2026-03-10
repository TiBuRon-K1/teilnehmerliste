from sqlalchemy import Column, Integer, String
from app.database import Base


class Teilnehmer(Base):
    __tablename__ = "teilnehmer"

    nk_id = Column(Integer, primary_key=True, index=True)  # N&K-ID
    anrede = Column(String, nullable=False)
    vorname = Column(String, nullable=False)
    nachname = Column(String, nullable=False)
    strasse = Column(String, nullable=False)
    hausnummer = Column(String, nullable=False)
    plz = Column(String, nullable=False)
    ort = Column(String, nullable=False)