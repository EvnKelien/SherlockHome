"""Domain models shared by the veille collectors and the daily workflow."""

from pydantic import BaseModel, ConfigDict, Field


class AnnonceBrute(BaseModel):
    model_config = ConfigDict(hide_input_in_errors=True)

    source: str
    id_source: str
    titre: str | None = None
    type_bien: str = "maison"
    surface_m2: float | None = None
    terrain_m2: float | None = None
    nb_pieces: int | None = None
    dpe: str | None = None
    prix_eur: float = Field(gt=0)
    rue: str | None = None
    code_insee: str | None = None
    ville: str | None = None
    lat: float | None = None
    lon: float | None = None
    url: str | None = None


class ResultatCollecte(BaseModel):
    model_config = ConfigDict(hide_input_in_errors=True)

    source: str
    annonces: list[AnnonceBrute] = Field(default_factory=list)
    erreur: str | None = None


class VenteBrute(BaseModel):
    model_config = ConfigDict(hide_input_in_errors=True)

    id_mutation: str | None = None
    date_mutation: str
    type_bien: str = "maison"
    surface_batie_m2: float | None = None
    surface_terrain_m2: float | None = None
    nb_pieces: int | None = None
    prix_eur: float = Field(gt=0)
    rue: str | None = None
    code_insee: str | None = None
    ville: str | None = None
    lat: float | None = None
    lon: float | None = None


class ResultatDvf(BaseModel):
    model_config = ConfigDict(hide_input_in_errors=True)

    ventes: list[VenteBrute] = Field(default_factory=list)
    erreur: str | None = None


class ResultatTaux(BaseModel):
    model_config = ConfigDict(hide_input_in_errors=True)

    taux_15_ans: float | None = None
    taux_20_ans: float | None = None
    taux_25_ans: float | None = None
    note: str | None = None


class ResumeIntegration(BaseModel):
    model_config = ConfigDict(hide_input_in_errors=True)

    par_source: dict[str, int] = Field(default_factory=dict)
    sources_ok: int = 0
    sources_total: int = 0
    erreurs: dict[str, str] = Field(default_factory=dict)
    nouveautes: int = 0
    baisses_prix: int = 0
    hausses_prix: int = 0
    sorties: int = 0


class ResumeDvf(BaseModel):
    model_config = ConfigDict(hide_input_in_errors=True)

    ventes_ajoutees: int = 0
    ventes_totales: int = 0
    erreur: str | None = None


class StatsZone(BaseModel):
    model_config = ConfigDict(hide_input_in_errors=True)

    zone_id: int
    zone_nom: str
    nb_offres_actives: int = 0
    nb_nouveautes: int = 0
    nb_baisses_prix_7j: int = 0
    nb_sorties_7j: int = 0
    prix_m2_median_annonces: float | None = None
    prix_m2_median_dvf: float | None = None
    nb_ventes_dvf_12m: int = 0
    variation_prix_m2_vs_30j_pct: float | None = None


class DonneesSynthese(BaseModel):
    model_config = ConfigDict(hide_input_in_errors=True)

    date: str
    zones: list[StatsZone] = Field(default_factory=list)
    taux_15_ans: float | None = None
    taux_20_ans: float | None = None
    taux_25_ans: float | None = None
    taux_note: str | None = None
    criteres: dict[str, str] = Field(default_factory=dict)
    erreurs_sources: dict[str, str] = Field(default_factory=dict)


class SyntheseDuJour(BaseModel):
    model_config = ConfigDict(hide_input_in_errors=True)

    titre: str
    resume_markdown: str
    faits_marquants: list[str] = Field(default_factory=list)
