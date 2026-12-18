"""One collection run's outcome for a source, so the dashboard can show who answers."""

from datetime import UTC, date, datetime

from sqlmodel import Field, SQLModel


class EtatSource(SQLModel, table=True):
    __tablename__ = "etat_source"

    id: int | None = Field(default=None, primary_key=True)
    date_collecte: date = Field(default_factory=lambda: datetime.now(UTC).date(), index=True)
    source: str = Field(index=True)
    nb_annonces: int = 0
    erreur: str | None = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
