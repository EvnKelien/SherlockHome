"""Reads and writes the taux_pret table: one row per observed day."""

from datetime import date

from sqlalchemy.ext.asyncio import AsyncSession
from sqlmodel import select

from db.models.taux_pret import TauxPret


async def upsert(session: AsyncSession, taux: TauxPret) -> bool:
    """Insert the day's rates or update the row; returns True when a new row was created."""
    statement = select(TauxPret).where(TauxPret.date_observation == taux.date_observation)
    existing = (await session.execute(statement)).scalars().first()
    if existing is not None:
        for field in ("taux_15_ans", "taux_20_ans", "taux_25_ans", "source"):
            value = getattr(taux, field)
            if value is not None:
                setattr(existing, field, value)
        session.add(existing)
        await session.commit()
        return False
    session.add(taux)
    await session.commit()
    return True


async def list_taux(session: AsyncSession, *, limit: int = 365) -> list[TauxPret]:
    statement = select(TauxPret).order_by(TauxPret.date_observation.desc()).limit(limit)
    return list((await session.execute(statement)).scalars().all())
