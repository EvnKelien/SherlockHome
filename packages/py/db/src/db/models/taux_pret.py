"""The average mortgage rates observed on one day."""

from datetime import date, datetime, timezone

from sqlalchemy import UniqueConstraint
from sqlmodel import Field, SQLModel


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class TauxPret(SQLModel, table=True):
    __tablename__ = "taux_pret"
    __table_args__ = (UniqueConstraint("date_observation",),)

    id: int | None = Field(default=None, primary_key=True)
    date_observation: date = Field(index=True)
    taux_15_ans: float | None = None
    taux_20_ans: float | None = None
    taux_25_ans: float | None = None
    source: str = ""
    date_creation: datetime = Field(default_factory=_utcnow)
