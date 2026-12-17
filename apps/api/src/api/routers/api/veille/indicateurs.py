"""Market indicator series per zone, for the dashboard's charts."""

from datetime import date, timedelta
from typing import Annotated

from fastapi import APIRouter, Query
from pydantic import BaseModel
from sqlmodel import select

from db.models.indicateur_marche import IndicateurMarche
from db.models.zone import Zone

from ._deps import SessionDep

router = APIRouter(tags=["indicateurs"])


class PointIndicateur(BaseModel):
    date_snapshot: date
    nb_offres_actives: int
    nb_nouveautes: int
    nb_baisses_prix_7j: int
    nb_sorties_7j: int
    prix_m2_median_annonces: float | None
    prix_m2_median_dvf: float | None
    nb_ventes_dvf_12m: int
    taux_20_ans: float | None


class SerieZone(BaseModel):
    zone_id: int
    zone_nom: str
    points: list[PointIndicateur]


@router.get("", operation_id="series_indicateurs")
async def series_indicateurs(
    session: SessionDep, jours: Annotated[int, Query(ge=7, le=730)] = 90
) -> list[SerieZone]:
    depuis = date.today() - timedelta(days=jours)
    zones = (await session.execute(select(Zone).where(Zone.active == True))).scalars().all()  # noqa: E712
    lignes = (
        await session.execute(
            select(IndicateurMarche)
            .where(IndicateurMarche.date_snapshot >= depuis)
            .order_by(IndicateurMarche.date_snapshot)
        )
    ).scalars().all()
    par_zone: dict[int, list[PointIndicateur]] = {}
    for ligne in lignes:
        par_zone.setdefault(ligne.zone_id, []).append(
            PointIndicateur(
                date_snapshot=ligne.date_snapshot,
                nb_offres_actives=ligne.nb_offres_actives,
                nb_nouveautes=ligne.nb_nouveautes,
                nb_baisses_prix_7j=ligne.nb_baisses_prix_7j,
                nb_sorties_7j=ligne.nb_sorties_7j,
                prix_m2_median_annonces=ligne.prix_m2_median_annonces,
                prix_m2_median_dvf=ligne.prix_m2_median_dvf,
                nb_ventes_dvf_12m=ligne.nb_ventes_dvf_12m,
                taux_20_ans=ligne.taux_20_ans,
            )
        )
    return [
        SerieZone(zone_id=zone.id or 0, zone_nom=zone.nom, points=par_zone.get(zone.id or 0, []))
        for zone in zones
    ]
