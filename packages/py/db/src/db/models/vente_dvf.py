"""A real sale from the DVF open data, the price actually paid."""

from datetime import date

from sqlmodel import Field, SQLModel


class VenteDvf(SQLModel, table=True):
    __tablename__ = "vente_dvf"

    id: int | None = Field(default=None, primary_key=True)
    id_mutation: str | None = Field(default=None, index=True)
    date_mutation: date = Field(index=True)
    type_bien: str = "maison"
    surface_batie_m2: float | None = None
    surface_terrain_m2: float | None = None
    nb_pieces: int | None = None
    prix_eur: float
    prix_m2: float | None = None
    rue: str | None = None
    code_insee: str | None = Field(default=None, index=True)
    ville: str | None = None
    lat: float | None = None
    lon: float | None = None
