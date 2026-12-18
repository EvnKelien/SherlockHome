"""One run of the daily veille: its state, its counts, and what each source did."""

from datetime import datetime, timezone

from sqlmodel import Field, SQLModel


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class CollecteRun(SQLModel, table=True):
    __tablename__ = "collecte_run"

    id: int | None = Field(default=None, primary_key=True)
    started_at: datetime = Field(default_factory=_utcnow)
    finished_at: datetime | None = None
    dry_run: bool = Field(default=False)
    # "en_cours", "termine" or "echec".
    statut: str = Field(default="en_cours")
    nb_annonces_vues: int = Field(default=0)
    nb_annonces_nouvelles: int = Field(default=0)
    nb_annonces_filtrees: int = Field(default=0)
    # JSON list of {"source": ..., "etat": ..., "message": ..., "vues": ..., "nouvelles": ...}.
    details_sources: str = Field(default="[]")
    # A one-line summary for the dashboard and the daily email.
    resume: str = ""
    date_creation: datetime = Field(default_factory=_utcnow)
