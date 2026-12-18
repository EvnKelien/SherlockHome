"""The filter criteria; a single row the workflow reads at every run."""

from fastapi import APIRouter

from db.accessors.critere import get_critere, save_critere
from db.models.critere import Critere

from api.session import SessionDep

router = APIRouter(tags=["criteres"])


@router.get("")
async def read_critere(session: SessionDep) -> Critere:
    return await get_critere(session)


@router.put("")
async def write_critere(session: SessionDep, critere: Critere) -> Critere:
    critere.id = 1
    return await save_critere(session, critere)
