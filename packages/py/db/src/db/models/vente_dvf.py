"""A real sale from the DVF open data: the ground truth the zone statistics rest on."""

from datetime import date, datetime, timezone

from sqlalchemy import UniqueConstraint
from sqlmodel import Field, SQLModel


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class VenteDvf(SQLModel, table=True):
    __tablename__ = "vente_dvf"
    __table_args__ = (UniqueConstraint("source_dvf", "id_mutation"),)

    id: int | None = Field(default=None, primary_key=True)
    # The DVF mutation id, unique within one dataset version.
    id_mutation: str = Field(index=True)
    # The dataset version the mutation came from, so a re-import of a newer file updates rows.
    source_dvf: str
    date_mutation: date = Field(index=True)
    commune: str = Field(index=True)
    code_insee: str = Field(index=True)
    adresse: str = ""
    latitude: float | None = None
    longitude: float | None = None
    type_bien: str = ""
    surface_m2: float | None = None
    prix_eur: int | None = None
    prix_m2: float | None = None
    date_creation: datetime = Field(default_factory=_utcnow)
