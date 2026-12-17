"""A house-sale listing observed on one source, deduplicated across sources by fingerprint."""

from datetime import UTC, datetime

from sqlmodel import Field, SQLModel


class Annonce(SQLModel, table=True):
    __tablename__ = "annonce"

    id: int | None = Field(default=None, primary_key=True)
    fingerprint: str = Field(index=True)
    source: str = Field(index=True)
    id_source: str
    titre: str | None = None
    type_bien: str = "maison"
    surface_m2: float | None = None
    terrain_m2: float | None = None
    nb_pieces: int | None = None
    dpe: str | None = None
    prix_eur: float
    prix_m2: float | None = None
    rue: str | None = None
    code_insee: str | None = Field(default=None, index=True)
    ville: str | None = None
    lat: float | None = None
    lon: float | None = None
    url: str | None = None
    statut: str = Field(default="active", index=True)  # "active" | "retiree"
    premiere_observation: datetime = Field(default_factory=lambda: datetime.now(UTC))
    derniere_observation: datetime = Field(default_factory=lambda: datetime.now(UTC))
