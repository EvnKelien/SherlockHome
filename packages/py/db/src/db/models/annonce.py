"""An annonce seen on a source, kept across runs so its price history accumulates."""

from datetime import date, datetime, timezone

from sqlalchemy import UniqueConstraint
from sqlmodel import Field, SQLModel


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Annonce(SQLModel, table=True):
    __tablename__ = "annonce"
    __table_args__ = (UniqueConstraint("source_id", "reference_externe"),)

    id: int | None = Field(default=None, primary_key=True)
    source_id: int = Field(foreign_key="source.id", index=True)
    # Stable identifier on the source (the site's own reference); unique per source.
    reference_externe: str = Field(index=True)
    url: str
    titre: str = ""
    commune: str = ""
    type_bien: str = ""
    prix_eur: int | None = None
    surface_m2: float | None = None
    terrain_m2: float | None = None
    nb_pieces: int | None = None
    neuf: bool = Field(default=False)
    latitude: float | None = None
    longitude: float | None = None
    # "adresse" when the geocoder matched the annonce's own address, "commune" when only
    # the commune's centre is known, None while not geocoded.
    precision_geo: str | None = None
    premiere_vue: date
    dernier_vue: date
    # False once the annonce disappears from the source.
    active: bool = Field(default=True)
    date_creation: datetime = Field(default_factory=_utcnow)
