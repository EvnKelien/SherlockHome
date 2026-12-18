"""Reads and writes the annonce table, keyed by (source_id, reference_externe)."""

from datetime import date

from sqlmodel import and_, select

from db.models.annonce import Annonce
from db.models.source import Source


async def get_by_reference(session: AsyncSession, source_id: int, reference_externe: str) -> Annonce | None:
    statement = select(Annonce).where(
        and_(Annonce.source_id == source_id, Annonce.reference_externe == reference_externe)
    )
    return (await session.execute(statement)).scalars().first()


async def create_or_update(
    session: AsyncSession,
    *,
    source_id: int,
    reference_externe: str,
    url: str,
    titre: str,
    commune: str,
    type_bien: str,
    prix_eur: int | None,
    surface_m2: float | None,
    terrain_m2: float | None,
    nb_pieces: int | None,
    neuf: bool,
    today: date,
) -> tuple[Annonce, bool]:
    """Insert the annonce or refresh the row the reference already owns.

    Returns the row and whether it is new. A changed price does not overwrite the
    current value: the price curve lives in the historique_prix table.
    """
    existing = await get_by_reference(session, source_id, reference_externe)
    if existing is not None:
        existing.url = url
        existing.titre = titre
        existing.prix_eur = prix_eur if prix_eur is not None else existing.prix_eur
        existing.surface_m2 = surface_m2 if surface_m2 is not None else existing.surface_m2
        existing.terrain_m2 = terrain_m2 if terrain_m2 is not None else existing.terrain_m2
        existing.nb_pieces = nb_pieces if nb_pieces is not None else existing.nb_pieces
        existing.neuf = neuf
        existing.dernier_vue = today
        existing.active = True
        session.add(existing)
        await session.commit()
        await session.refresh(existing)
        return existing, False
    annonce = Annonce(
        source_id=source_id,
        reference_externe=reference_externe,
        url=url,
        titre=titre,
        commune=commune,
        type_bien=type_bien,
        prix_eur=prix_eur,
        surface_m2=surface_m2,
        terrain_m2=terrain_m2,
        nb_pieces=nb_pieces,
        neuf=neuf,
        premiere_vue=today,
        dernier_vue=today,
    )
    session.add(annonce)
    await session.commit()
    await session.refresh(annonce)
    return annonce, True


async def mark_missing_inactive(session: AsyncSession, source_id: int, seen_ids: set[int], today: date) -> int:
    """Flag the source's annonces absent from this run's harvest as inactive."""
    statement = select(Annonce).where(and_(Annonce.source_id == source_id, Annonce.active))
    missing = [a for a in (await session.execute(statement)).scalars().all() if a.id not in seen_ids]
    for annonce in missing:
        annonce.active = False
        annonce.dernier_vue = today
        session.add(annonce)
    if missing:
        await session.commit()
    return len(missing)


async def list_annonces(
    session: AsyncSession,
    *,
    active_only: bool = True,
    commune: str | None = None,
    source_id: int | None = None,
    limit: int = 500,
) -> list[tuple[Annonce, Source]]:
    statement = select(Annonce, Source).join(Source, Annonce.source_id == Source.id)
    if active_only:
        statement = statement.where(Annonce.active)
    if commune:
        statement = statement.where(Annonce.commune == commune)
    if source_id is not None:
        statement = statement.where(Annonce.source_id == source_id)
    statement = statement.order_by(Annonce.dernier_vue.desc(), Annonce.id.desc()).limit(limit)
    return [(annonce, source) for annonce, source in (await session.execute(statement)).scalars().all()]
