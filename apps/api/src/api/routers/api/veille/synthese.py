"""The daily synthesis: latest, plus the stored history."""

from datetime import date

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from sqlmodel import select

from db.models.synthese_journaliere import SyntheseJournaliere

from ._deps import SessionDep

router = APIRouter(tags=["synthese"])


class SyntheseLecture(BaseModel):
    date_synthese: date
    resume_md: str
    faits_marquants: list[str]
    nb_nouveautes: int
    nb_baisses_prix: int
    sources_ok: int
    sources_total: int
    created_at: str


def _lecture(ligne: SyntheseJournaliere) -> SyntheseLecture:
    import json

    try:
        contenu = json.loads(ligne.donnees_json)
    except ValueError:
        contenu = {}
    return SyntheseLecture(
        date_synthese=ligne.date_synthese,
        resume_md=ligne.resume_md,
        faits_marquants=contenu.get("faits_marquants", []),
        nb_nouveautes=ligne.nb_nouveautes,
        nb_baisses_prix=ligne.nb_baisses_prix,
        sources_ok=ligne.sources_ok,
        sources_total=ligne.sources_total,
        created_at=ligne.created_at.isoformat(),
    )


@router.get("", operation_id="derniere_synthese")
async def derniere_synthese(session: SessionDep) -> SyntheseLecture:
    ligne = (
        await session.execute(
            select(SyntheseJournaliere).order_by(SyntheseJournaliere.date_synthese.desc())
        )
    ).scalars().first()
    if ligne is None:
        raise HTTPException(404, "aucune synthèse pour l'instant: lancez une collecte")
    return _lecture(ligne)


@router.get("/historique", operation_id="historique_syntheses")
async def historique_syntheses(
    session: SessionDep, jours: int = 30
) -> list[SyntheseLecture]:
    lignes = (
        await session.execute(
            select(SyntheseJournaliere)
            .order_by(SyntheseJournaliere.date_synthese.desc())
            .limit(jours)
        )
    ).scalars().all()
    return [_lecture(ligne) for ligne in lignes]
