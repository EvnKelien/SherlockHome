"""A daily market snapshot for one zone."""

from datetime import date

from sqlmodel import Field, SQLModel


class IndicateurMarche(SQLModel, table=True):
    __tablename__ = "indicateur_marche"

    id: int | None = Field(default=None, primary_key=True)
    zone_id: int = Field(index=True)
    date_snapshot: date = Field(index=True)
    nb_offres_actives: int = 0
    nb_nouveautes: int = 0
    nb_baisses_prix_7j: int = 0
    nb_sorties_7j: int = 0
    prix_m2_median_annonces: float | None = None
    prix_m2_median_dvf: float | None = None
    nb_ventes_dvf_12m: int = 0
    taux_15_ans: float | None = None
    taux_20_ans: float | None = None
    taux_25_ans: float | None = None
