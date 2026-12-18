"""The filter criteria applied to every annonce before it is stored; a single row (id=1)."""

from datetime import datetime, timezone

from sqlmodel import Field, SQLModel


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Critere(SQLModel, table=True):
    __tablename__ = "critere"

    id: int | None = Field(default=None, primary_key=True)
    type_bien: str = Field(default="maison")
    prix_max_eur: int = Field(default=330_000)
    surface_min_m2: float = Field(default=100.0)
    terrain_min_m2: float | None = Field(default=200.0)
    # False: annonces flagged neuf are filtered out.
    neuf_autorise: bool = Field(default=False)
    date_modification: datetime = Field(default_factory=_utcnow)
