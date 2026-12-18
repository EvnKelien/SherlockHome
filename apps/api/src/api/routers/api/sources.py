"""The sources: the agency sites the veille consults."""

from fastapi import APIRouter, HTTPException

from db.accessors.source import create_source, delete_source, get_source, list_sources, update_source
from db.models.source import Source

from api.session import SessionDep

router = APIRouter(tags=["sources"])


@router.get("")
async def get_sources(session: SessionDep) -> list[Source]:
    return await list_sources(session, active_only=False)


@router.post("")
async def post_source(session: SessionDep, source: Source) -> Source:
    if source.scraper not in ("lavisite", "ladresse"):
        raise HTTPException(status_code=422, detail="scraper inconnu: lavisite ou ladresse attendus")
    source.id = None
    return await create_source(session, source)


@router.patch("/{source_id}")
async def patch_source(session: SessionDep, source_id: int, source: Source) -> Source:
    existing = await get_source(session, source_id)
    if existing is None:
        raise HTTPException(status_code=404, detail="source inconnue")
    for field in ("nom", "url_recherche", "active"):
        setattr(existing, field, getattr(source, field))
    return await update_source(session, existing)


@router.delete("/{source_id}")
async def remove_source(session: SessionDep, source_id: int) -> dict:
    existing = await get_source(session, source_id)
    if existing is None:
        raise HTTPException(status_code=404, detail="source inconnue")
    await delete_source(session, existing)
    return {"ok": True}
