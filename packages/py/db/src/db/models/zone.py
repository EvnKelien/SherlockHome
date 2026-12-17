"""A geographic watch area: a commune or a circle around an address."""

from datetime import UTC, datetime

from sqlmodel import Field, SQLModel


class Zone(SQLModel, table=True):
    __tablename__ = "zone"

    id: int | None = Field(default=None, primary_key=True)
    nom: str = Field(unique=True)
    type_zone: str = Field(default="commune", index=True)  # "commune" | "rayon"
    code_insee: str | None = Field(default=None, index=True)
    adresse: str | None = None
    lat: float | None = None
    lon: float | None = None
    rayon_km: float | None = None
    active: bool = True
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
