"""Zone snapshot handed to the collectors: the config data they need, nothing else."""

from pydantic import BaseModel, ConfigDict


class ZoneGeo(BaseModel):
    model_config = ConfigDict(hide_input_in_errors=True)

    id: int
    nom: str
    type_zone: str  # "commune" | "rayon"
    code_insee: str | None = None
    adresse: str | None = None
    lat: float | None = None
    lon: float | None = None
    rayon_km: float | None = None
