"""Reads and writes the zone table."""

from sqlalchemy.ext.asyncio import AsyncSession
from sqlmodel import select

from db.models.zone import Zone


async def list_zones(session: AsyncSession, *, active_only: bool = True) -> list[Zone]:
    statement = select(Zone)
    if active_only:
        statement = statement.where(Zone.active)
    return list((await session.execute(statement.order_by(Zone.nom))).scalars().all())


async def get_zone(session: AsyncSession, zone_id: int) -> Zone | None:
    return await session.get(Zone, zone_id)


async def create_zone(session: AsyncSession, zone: Zone) -> Zone:
    session.add(zone)
    await session.commit()
    await session.refresh(zone)
    return zone


async def update_zone(session: AsyncSession, zone: Zone) -> Zone:
    session.add(zone)
    await session.commit()
    await session.refresh(zone)
    return zone


async def delete_zone(session: AsyncSession, zone: Zone) -> None:
    await session.delete(zone)
    await session.commit()
