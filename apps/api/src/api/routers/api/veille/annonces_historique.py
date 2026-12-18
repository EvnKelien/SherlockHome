"""The observed prices of one listing: the price history behind the trend."""

from typing import Annotated

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel
from sqlmodel import select

from db.models.annonce import Annonce
from db.models.historique_prix import HistoriquePrix

from ._deps import SessionDep

router = APIRouter(tags=["annonces"])


class PrixObserve(BaseModel):
    date_observation: str
    prix_eur: float
    variation_eur: float | None
    variation_pct: float | None


@router.get("", operation_id="historique_prix_annonce")
async def historique_prix_annonce(
    session: SessionDep,
    annonce_id: Annotated[int, Query(ge=1)],
) -> list[PrixObserve]:
    annonce = (
        await session.execute(select(Annonce).where(Annonce.id == annonce_id))
    ).scalars().first()
    if annonce is None:
        raise HTTPException(status_code=404, detail="annonce inconnue")
    observations = (
        await session.execute(
            select(HistoriquePrix)
            .where(HistoriquePrix.fingerprint == annonce.fingerprint)
            .order_by(HistoriquePrix.date_observation)
        )
    ).scalars().all()
    return [
        PrixObserve(
            date_observation=observation.date_observation.isoformat(),
            prix_eur=observation.prix_eur,
            variation_eur=observation.variation_eur,
            variation_pct=observation.variation_pct,
        )
        for observation in observations
    ]
