"""A source of annonces: an agency site with its scraper key and its last collect state."""

from datetime import datetime, timezone

from sqlmodel import Field, SQLModel


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Source(SQLModel, table=True):
    __tablename__ = "source"

    id: int | None = Field(default=None, primary_key=True)
    nom: str
    # Key of the scraper module in worker.scrapers that knows how to read this site.
    scraper: str
    # Search URL template: {commune} is replaced by the slug or query form of each watched commune.
    url_recherche: str
    active: bool = Field(default=True)
    # "ok", "erreur" or "indisponible"; None before the first collect.
    dernier_etat: str | None = None
    dernier_message: str | None = None
    derniere_collecte: datetime | None = None
    date_creation: datetime = Field(default_factory=_utcnow)
