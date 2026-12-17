"""Buyer criteria: read and replace the key/value configuration."""

from fastapi import APIRouter
from pydantic import BaseModel
from sqlmodel import select

from db.models.critere import Critere

from ._deps import SessionDep

router = APIRouter(tags=["criteres"])

CLEFS_CONNUES = (
    "budget_max_eur",
    "surface_min_m2",
    "terrain_min_m2",
    "pieces_min",
    "dpe_exclus",
)


class CriteresLecture(BaseModel):
    criteres: dict[str, str]


@router.get("", operation_id="lire_criteres")
async def lire_criteres(session: SessionDep) -> CriteresLecture:
    lignes = (await session.execute(select(Critere))).scalars().all()
    return CriteresLecture(criteres={ligne.cle: ligne.valeur for ligne in lignes})


@router.put("", operation_id="ecrire_criteres")
async def ecrire_criteres(donnees: CriteresLecture, session: SessionDep) -> CriteresLecture:
    lignes = {ligne.cle: ligne for ligne in (await session.execute(select(Critere))).scalars().all()}
    for cle, valeur in donnees.criteres.items():
        if cle not in CLEFS_CONNUES:
            continue
        if cle in lignes:
            lignes[cle].valeur = valeur
        else:
            session.add(Critere(cle=cle, valeur=valeur))
    await session.commit()
    lignes = {ligne.cle: ligne for ligne in (await session.execute(select(Critere))).scalars().all()}
    return CriteresLecture(criteres={cle: ligne.valeur for cle, ligne in lignes.items()})
