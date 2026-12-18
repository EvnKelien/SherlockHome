"""Reads and writes the historique_prix table: one price point per annonce per day."""

from datetime import date

from sqlmodel import and_, select

from db.models.historique_prix import HistoriquePrix


async def record_price(session: AsyncSession, annonce_id: int, day: date, prix_eur: int) -> bool:
    """Insert today's price point; returns False when one already exists for that day."""
    statement = select(HistoriquePrix).where(
        and_(HistoriquePrix.annonce_id == annonce_id, HistoriquePrix.date_observation == day)
    )
    if (await session.execute(statement)).scalars().first() is not None:
        return False
    session.add(HistoriquePrix(annonce_id=annonce_id, date_observation=day, prix_eur=prix_eur))
    await session.commit()
    return True


async def list_for_annonces(session: AsyncSession, annonce_ids: list[int]) -> list[HistoriquePrix]:
    if not annonce_ids:
        return []
    statement = (
        select(HistoriquePrix)
        .where(HistoriquePrix.annonce_id.in_(annonce_ids))
        .order_by(HistoriquePrix.date_observation)
    )
    return list((await session.execute(statement)).scalars().all())
