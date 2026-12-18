"""Reads and writes the critere table: one row (id=1) the workflow reads at every run."""


from db.models.critere import Critere


async def get_critere(session: AsyncSession) -> Critere:
    critere = await session.get(Critere, 1)
    if critere is None:
        critere = Critere(id=1)
        session.add(critere)
        await session.commit()
        await session.refresh(critere)
    return critere


async def save_critere(session: AsyncSession, critere: Critere) -> Critere:
    session.add(critere)
    await session.commit()
    await session.refresh(critere)
    return critere
