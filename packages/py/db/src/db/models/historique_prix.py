"""One observed price of one annonce on one day; the annonce's price curve."""

from datetime import date, datetime, timezone

from sqlalchemy import UniqueConstraint
from sqlmodel import Field, SQLModel


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class HistoriquePrix(SQLModel, table=True):
    __tablename__ = "historique_prix"
    __table_args__ = (UniqueConstraint("annonce_id", "date_observation"),)

    id: int | None = Field(default=None, primary_key=True)
    annonce_id: int = Field(foreign_key="annonce.id", index=True)
    date_observation: date = Field(index=True)
    prix_eur: int
    date_creation: datetime = Field(default_factory=_utcnow)
