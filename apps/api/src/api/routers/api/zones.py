"""The zones the veille watches: communes and discs around an address."""

from fastapi import APIRouter, HTTPException

from db.accessors.zone import create_zone, delete_zone, get_zone, list_zones, update_zone
from db.models.zone import Zone

from api.session import SessionDep

router = APIRouter(tags=["zones"])


@router.get("")
async def get_zones(session: SessionDep) -> list[Zone]:
    return await list_zones(session, active_only=False)


@router.post("")
async def post_zone(session: SessionDep, zone: Zone) -> Zone:
    if zone.type_zone == "rayon" and (zone.latitude is None or zone.longitude is None):
        raise HTTPException(status_code=422, detail="une zone rayon exige latitude et longitude")
    zone.id = None
    return await create_zone(session, zone)


@router.put("/{zone_id}")
async def put_zone(session: SessionDep, zone_id: int, zone: Zone) -> Zone:
    existing = await get_zone(session, zone_id)
    if existing is None:
        raise HTTPException(status_code=404, detail="zone inconnue")
    for field in ("nom", "type_zone", "code_insee", "adresse", "latitude", "longitude", "rayon_m", "active"):
        setattr(existing, field, getattr(zone, field))
    return await update_zone(session, existing)


@router.delete("/{zone_id}")
async def remove_zone(session: SessionDep, zone_id: int) -> dict:
    existing = await get_zone(session, zone_id)
    if existing is None:
        raise HTTPException(status_code=404, detail="zone inconnue")
    await delete_zone(session, existing)
    return {"ok": True}
