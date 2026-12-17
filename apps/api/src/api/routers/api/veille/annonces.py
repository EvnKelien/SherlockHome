"""Listing search with the buyer's filters, deduplicated across sources by fingerprint."""

from datetime import UTC, datetime, timedelta
from typing import Annotated, Literal

from fastapi import APIRouter, Query
from pydantic import BaseModel
from sqlmodel import select

from db.models.annonce import Annonce

from ._deps import SessionDep

router = APIRouter(tags=["annonces"])


class AnnonceLecture(BaseModel):
    id: int
    fingerprint: str
    sources: list[str]
    titre: str | None
    surface_m2: float | None
    terrain_m2: float | None
    nb_pieces: int | None
    dpe: str | None
    prix_eur: float
    prix_m2: float | None
    rue: str | None
    ville: str | None
    code_insee: str | None
    lat: float | None
    lon: float | None
    url: str | None
    statut: str
    premiere_observation: datetime
    derniere_observation: datetime


@router.get("", operation_id="lister_annonces")
async def lister_annonces(
    session: SessionDep,
    zone_id: Annotated[int | None, Query()] = None,
    statut: Annotated[Literal["active", "retiree", "toutes"], Query()] = "active",
    prix_max: Annotated[float | None, Query(gt=0)] = None,
    surface_min: Annotated[float | None, Query(gt=0)] = None,
    pieces_min: Annotated[int | None, Query(ge=1)] = None,
    dpe_exclus: Annotated[str | None, Query()] = None,
    depuis_jours: Annotated[int | None, Query(ge=1, le=365)] = None,
    dedup: Annotated[bool, Query()] = True,
    limit: Annotated[int, Query(ge=1, le=1000)] = 300,
) -> list[AnnonceLecture]:
    from worker.veille.store import _dans_zone
    from worker.veille.zone_geo import ZoneGeo
    from db.models.zone import Zone

    annonces = (
        await session.execute(select(Annonce).order_by(Annonce.derniere_observation.desc()))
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
    dpe_exclus_set = {code.strip().upper() for code in (dpe_exclus or "").split(",") if code.strip()}
    depuis = datetime.now(UTC) - timedelta(days=depuis_jours) if depuis_jours else None

    resultats: dict[str, AnnonceLecture] = {}
    for annonce in annonces:
        if zone and not _dans_zone(
            zone=zone, code_insee=annonce.code_insee, lat=annonce.lat, lon=annonce.lon
        ):
            continue
        if statut != "toutes" and annonce.statut != statut:
            continue
        if prix_max and annonce.prix_eur > prix_max:
            continue
        if surface_min and (annonce.surface_m2 or 0) < surface_min:
            continue
        if pieces_min and (annonce.nb_pieces or 0) < pieces_min:
            continue
        if dpe_exclus_set and annonce.dpe and annonce.dpe.upper() in dpe_exclus_set:
            continue
        if depuis and annonce.premiere_observation < depuis:
            continue
        lecture = AnnonceLecture(
            id=annonce.id or 0,
            fingerprint=annonce.fingerprint,
            sources=[annonce.source],
            titre=annonce.titre,
            surface_m2=annonce.surface_m2,
            terrain_m2=annonce.terrain_m2,
            nb_pieces=annonce.nb_pieces,
            dpe=annonce.dpe,
            prix_eur=annonce.prix_eur,
            prix_m2=annonce.prix_m2,
            rue=annonce.rue,
            ville=annonce.ville,
            code_insee=annonce.code_insee,
            lat=annonce.lat,
            lon=annonce.lon,
            url=annonce.url,
            statut=annonce.statut,
            premiere_observation=annonce.premiere_observation,
            derniere_observation=annonce.derniere_observation,
        )
        if not dedup:
            resultats[f"{annonce.id}"] = lecture
            continue
        connue = resultats.get(annonce.fingerprint)
        if connue is None:
            resultats[annonce.fingerprint] = lecture
        else:
            connue.sources.append(annonce.source)
            if annonce.prix_eur < connue.prix_eur:
                connue.prix_eur = annonce.prix_eur
    return list(resultats.values())[:limit]
