"""One observed price of a listing fingerprint, with the change from the previous observation."""

from datetime import UTC, datetime

from sqlmodel import Field, SQLModel


class HistoriquePrix(SQLModel, table=True):
    __tablename__ = "historique_prix"

    id: int | None = Field(default=None, primary_key=True)
    fingerprint: str = Field(index=True)
    source: str
    prix_eur: float
    variation_eur: float | None = None
    variation_pct: float | None = None
    date_observation: datetime = Field(default_factory=lambda: datetime.now(UTC), index=True)
