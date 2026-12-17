"""The AI daily synthesis, computed only from the indicators stored in the database."""

from datetime import date
from datetime import datetime

from sqlmodel import Field, SQLModel


class SyntheseJournaliere(SQLModel, table=True):
    __tablename__ = "synthese_journaliere"

    id: int | None = Field(default=None, primary_key=True)
    date_synthese: date = Field(unique=True)
    resume_md: str
    donnees_json: str
    nb_nouveautes: int = 0
    nb_baisses_prix: int = 0
    sources_ok: int = 0
    sources_total: int = 0
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
