"""Reads and writes the collecte_run table: the history and state of every run."""

from datetime import datetime, timezone

from sqlalchemy.ext.asyncio import AsyncSession
from sqlmodel import select

from db.models.collecte_run import CollecteRun


async def create(session: AsyncSession, *, dry_run: bool) -> CollecteRun:
    run = CollecteRun(dry_run=dry_run)
    session.add(run)
    await session.commit()
    await session.refresh(run)
    return run


async def finish(
    session: AsyncSession,
    run: CollecteRun,
    *,
    statut: str,
    nb_annonces_vues: int,
    nb_annonces_nouvelles: int,
    nb_annonces_filtrees: int,
    details_sources: str,
    resume: str,
) -> CollecteRun:
    run.finished_at = datetime.now(timezone.utc)
    run.statut = statut
    run.nb_annonces_vues = nb_annonces_vues
    run.nb_annonces_nouvelles = nb_annonces_nouvelles
    run.nb_annonces_filtrees = nb_annonces_filtrees
    run.details_sources = details_sources
    run.resume = resume
    session.add(run)
    await session.commit()
    await session.refresh(run)
    return run


async def list_runs(session: AsyncSession, *, limit: int = 30) -> list[CollecteRun]:
    statement = select(CollecteRun).order_by(CollecteRun.started_at.desc()).limit(limit)
    return list((await session.execute(statement)).scalars().all())


async def get_last_run(session: AsyncSession) -> CollecteRun | None:
    statement = select(CollecteRun).order_by(CollecteRun.started_at.desc()).limit(1)
    return (await session.execute(statement)).scalars().first()
