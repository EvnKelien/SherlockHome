"""A zone the veille watches: either a whole commune or a disc around an address."""

from datetime import datetime, timezone

from sqlmodel import Field, SQLModel


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Zone(SQLModel, table=True):
    __tablename__ = "zone"

    id: int | None = Field(default=None, primary_key=True)
    nom: str
    # "commune" watches every annonce whose commune matches; "rayon" watches a disc
    # centred on (latitude, longitude) with a radius in metres.
    type_zone: str = Field(default="commune")
    code_insee: str | None = None
    adresse: str | None = None
    latitude: float | None = None
    longitude: float | None = None
    rayon_m: int | None = None
    active: bool = Field(default=True)
    date_creation: datetime = Field(default_factory=_utcnow)
