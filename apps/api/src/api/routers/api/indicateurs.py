"""The market indicators: the rates history and the zone statistics from real DVF sales."""

import statistics
from datetime import date, timedelta

from pydantic import BaseModel
from fastapi import APIRouter, Query

from db.accessors.taux_pret import list_taux
from db.accessors.vente_dvf import list_in_bbox
from db.models.taux_pret import TauxPret
from worker.scrapers.ban import haversine_m

from api.session import SessionDep

router = APIRouter(tags=["indicateurs"])


class TauxLu(BaseModel):
    date_observation: date
    taux_15_ans: float | None
    taux_20_ans: float | None
    taux_25_ans: float | None
    source: str


class StatsZone(BaseModel):
    nb_ventes: int
    prix_m2_median: float | None
    prix_m2_moyen: float | None
    surface_m2_mediane: float | None
    par_mois: list[MoisStats]


class MoisStats(BaseModel):
    mois: str
    nb_ventes: int
    prix_m2_median: float | None


@router.get("/taux")
async def get_taux(session: SessionDep, limit: int = 365) -> list[TauxLu]:
    rows = await list_taux(session, limit=limit)
    return [
        TauxLu(
            date_observation=row.date_observation,
            taux_15_ans=row.taux_15_ans,
            taux_20_ans=row.taux_20_ans,
            taux_25_ans=row.taux_25_ans,
            source=row.source,
        )
        for row in reversed(rows)
    ]


@router.get("/dvf/stats")
async def get_stats_zone(
    session: SessionDep,
    lat: Annotated[float | None, Query()] = None,
    lon: Annotated[float | None, Query()] = None,
    rayon_m: Annotated[int, Query(ge=100, le=50_000)] = 1000,
    code_insee: str | None = None,
    mois_historique: Annotated[int, Query(ge=1, le=60)] = 24,
) -> StatsZone:
    """The real sales around a point (a disc) or in one commune, over the last months."""
    date_min = date.today() - timedelta(days=30 * mois_historique)
    if lat is None and not code_insee:
        return StatsZone(nb_ventes=0, prix_m2_median=None, prix_m2_moyen=None,
                         surface_m2_mediane=None, par_mois=[])
    ventes = await list_in_bbox(session, code_insee=code_insee, date_min=date_min)
    if lat is not None and lon is not None:
        ventes = [
            v for v in ventes
            if v.latitude is not None and v.longitude is not None
            and haversine_m(lat, lon, v.latitude, v.longitude) <= rayon_m
        ]
    prix_m2 = [v.prix_m2 for v in ventes if v.prix_m2]
    surfaces = [v.surface_m2 for v in ventes if v.surface_m2]
    par_mois = _par_mois(ventes)
    return StatsZone(
        nb_ventes=len(ventes),
        prix_m2_median=round(statistics.median(prix_m2), 1) if prix_m2 else None,
        prix_m2_moyen=round(statistics.fmean(prix_m2), 1) if prix_m2 else None,
        surface_m2_mediane=round(statistics.median(surfaces), 1) if surfaces else None,
        par_mois=par_mois,
    )


def _par_mois(ventes: list) -> list[MoisStats]:
    groups: dict[str, list[float]] = {}
    for vente in ventes:
        if vente.prix_m2 is None:
            continue
        key = vente.date_mutation.strftime("%Y-%m")
        groups.setdefault(key, []).append(vente.prix_m2)
    return [
        MoisStats(
            mois=key,
            nb_ventes=len(values),
            prix_m2_median=round(statistics.median(values), 1),
        )
        for key, values in sorted(groups.items())
    ]
