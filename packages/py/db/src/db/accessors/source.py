"""Reads and writes the source table, and records how its last collect went."""

from datetime import datetime, timezone

from sqlalchemy.ext.asyncio import AsyncSession
from sqlmodel import select

from db.models.source import Source


async def list_sources(session: AsyncSession, *, active_only: bool = True) -> list[Source]:
    statement = select(Source)
    if active_only:
        statement = statement.where(Source.active)
    return list((await session.execute(statement.order_by(Source.nom))).scalars().all())


async def get_source(session: AsyncSession, source_id: int) -> Source | None:
    return await session.get(Source, source_id)


async def create_source(session: AsyncSession, source: Source) -> Source:
    session.add(source)
    await session.commit()
    await session.refresh(source)
    return source


async def update_source(session: AsyncSession, source: Source) -> Source:
    session.add(source)
    await session.commit()
    await session.refresh(source)
    return source


async def delete_source(session: AsyncSession, source: Source) -> None:
    await session.delete(source)
    await session.commit()


async def record_collect_state(
    session: AsyncSession,
    source: Source,
    *,
    etat: str,
    message: str | None = None,
) -> Source:
    source.dernier_etat = etat
    source.dernier_message = message
    source.derniere_collecte = datetime.now(timezone.utc)
    return await update_source(session, source)
