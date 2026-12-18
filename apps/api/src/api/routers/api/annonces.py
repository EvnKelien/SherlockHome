"""The annonces: the current list, one annonce's price curve, and the map points."""

from datetime import date

from pydantic import BaseModel
from fastapi import APIRouter, HTTPException

from db.accessors.annonce import list_annonces
from db.accessors.historique_prix import list_for_annonces
from db.models.annonce import Annonce

from api.session import SessionDep

router = APIRouter(tags=["annonces"])


class AnnonceAvecSource(BaseModel):
    annonce: Annonce
    source_nom: str


class PointCarte(BaseModel):
    id: int
    titre: str
    commune: str
    prix_eur: int | None
    surface_m2: float | None
    terrain_m2: float | None
    nb_pieces: int | None
    latitude: float | None
    longitude: float | None
    precision_geo: str | None
    premiere_vue: date
    url: str
    source_nom: str


class PrixPoint(BaseModel):
    date_observation: date
    prix_eur: int


@router.get("")
async def get_annonces(
    session: SessionDep,
    commune: str | None = None,
    source_id: int | None = None,
    limit: int = 200,
) -> list[AnnonceAvecSource]:
    rows = await list_annonces(session, commune=commune, source_id=source_id, limit=limit)
    return [AnnonceAvecSource(annonce=annonce, source_nom=source.nom) for annonce, source in rows]


@router.get("/carte")
async def get_carte(session: SessionDep, commune: str | None = None) -> list[PointCarte]:
    rows = await list_annonces(session, commune=commune, limit=500)
    return [
        PointCarte(
            id=annonce.id or 0,
            titre=annonce.titre,
            commune=annonce.commune,
            prix_eur=annonce.prix_eur,
            surface_m2=annonce.surface_m2,
            terrain_m2=annonce.terrain_m2,
            nb_pieces=annonce.nb_pieces,
            latitude=annonce.latitude,
            longitude=annonce.longitude,
            precision_geo=annonce.precision_geo,
            premiere_vue=annonce.premiere_vue,
            url=annonce.url,
            source_nom=source.nom,
        )
        for annonce, source in rows
        if annonce.latitude is not None and annonce.longitude is not None
    ]


@router.get("/{annonce_id}/prix")
async def get_prix(session: SessionDep, annonce_id: int) -> list[PrixPoint]:
    annonce = await session.get(Annonce, annonce_id)
    if annonce is None:
        raise HTTPException(status_code=404, detail="annonce inconnue")
    points = await list_for_annonces(session, [annonce_id])
    return [PrixPoint(date_observation=p.date_observation, prix_eur=p.prix_eur) for p in points]
