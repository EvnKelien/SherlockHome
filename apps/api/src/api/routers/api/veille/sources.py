"""How every watched source behaved: the dashboard's who-answered-and-who-failed table."""

from datetime import UTC, datetime, timedelta

from fastapi import APIRouter
from pydantic import BaseModel
from sqlmodel import select

from db.models.annonce import Annonce
from db.models.etat_source import EtatSource

from ._deps import SessionDep

router = APIRouter(tags=["sources"])


class SourceLecture(BaseModel):
    source: str
    date_collecte: str
    nb_annonces: int
    erreur: str | None
    nb_actives: int


@router.get("", operation_id="lister_sources")
async def lister_sources(session: SessionDep) -> list[SourceLecture]:
    limite = datetime.now(UTC) - timedelta(hours=48)
    etats = (
        await session.execute(select(EtatSource).order_by(EtatSource.created_at.desc()))
    ).scalars().all()
    actives = (
        await session.execute(
            select(Annonce).where(Annonce.statut == "active", Annonce.derniere_observation >= limite)
        )
    ).scalars().all()
    nb_actives: dict[str, int] = {}
    for annonce in actives:
        nb_actives[annonce.source] = nb_actives.get(annonce.source, 0) + 1

    vus: set[str] = set()
    resultats: list[SourceLecture] = []
    for etat in etats:
        if etat.source in vus:
            continue
        vus.add(etat.source)
        resultats.append(
            SourceLecture(
                source=etat.source,
                date_collecte=etat.date_collecte.isoformat(),
                nb_annonces=etat.nb_annonces,
                erreur=etat.erreur,
                nb_actives=nb_actives.get(etat.source, 0),
            )
        )
    return resultats
