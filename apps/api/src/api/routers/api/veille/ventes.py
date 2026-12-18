"""Real sales from the DVF open data, listed so each one can be inspected."""

from typing import Annotated, Literal

from fastapi import APIRouter, Query
from pydantic import BaseModel
from sqlmodel import select

from db.models.vente_dvf import VenteDvf

from ._deps import SessionDep

router = APIRouter(tags=["ventes"])


class VenteLecture(BaseModel):
    id: int
    id_mutation: str | None
    date_mutation: str
    type_bien: str
    surface_batie_m2: float | None
    surface_terrain_m2: float | None
    nb_pieces: int | None
    prix_eur: float
    prix_m2: float | None
    rue: str | None
    ville: str | None
    code_insee: str | None
    lat: float | None
    lon: float | None


@router.get("", operation_id="lister_ventes")
async def lister_ventes(
    session: SessionDep,
    zone_id: Annotated[int | None, Query()] = None,
    type_bien: Annotated[Literal["maison", "tous"], Query()] = "maison",
    depuis_annee: Annotated[int | None, Query(ge=2000, le=2100)] = None,
    limit: Annotated[int, Query(ge=1, le=2000)] = 500,
) -> list[VenteLecture]:
    from worker.veille.store import _dans_zone
    from worker.veille.zone_geo import ZoneGeo
    from db.models.zone import Zone

    ventes = (
        await session.execute(select(VenteDvf).order_by(VenteDvf.date_mutation.desc()))
    ).scalars().all()
    zones_rows = (await session.execute(select(Zone))).scalars().all()
    zones = [
        ZoneGeo(
            id=zone.id or 0,
            nom=zone.nom,
            type_zone=zone.type_zone,
            code_insee=zone.code_insee,
            adresse=zone.adresse,
            lat=zone.lat,
            lon=zone.lon,
            rayon_km=zone.rayon_km,
        )
        for zone in zones_rows
    ]
    zone = next((z for z in zones if z.id == zone_id), None) if zone_id else None

    resultats: list[VenteLecture] = []
    for vente in ventes:
        if type_bien != "tous" and vente.type_bien != type_bien:
            continue
        if depuis_annee and vente.date_mutation.year < depuis_annee:
            continue
        if zone and not _dans_zone(
            zone=zone, code_insee=vente.code_insee, lat=vente.lat, lon=vente.lon
        ):
            continue
        resultats.append(
            VenteLecture(
                id=vente.id or 0,
                id_mutation=vente.id_mutation,
                date_mutation=vente.date_mutation.isoformat(),
                type_bien=vente.type_bien,
                surface_batie_m2=vente.surface_batie_m2,
                surface_terrain_m2=vente.surface_terrain_m2,
                nb_pieces=vente.nb_pieces,
                prix_eur=vente.prix_eur,
                prix_m2=vente.prix_m2,
                rue=vente.rue,
                ville=vente.ville,
                code_insee=vente.code_insee,
                lat=vente.lat,
                lon=vente.lon,
            )
        )
        if len(resultats) >= limit:
            break
    return resultats
