"""Reads and writes the vente_dvf table: real sales the zone statistics aggregate."""

from datetime import date

from sqlmodel import and_, select

from db.models.vente_dvf import VenteDvf


async def upsert(session: AsyncSession, vente: VenteDvf) -> bool:
    """Insert the sale or refresh it; returns True when a new row was created."""
    statement = select(VenteDvf).where(
        and_(VenteDvf.source_dvf == vente.source_dvf, VenteDvf.id_mutation == vente.id_mutation)
    )
    existing = (await session.execute(statement)).scalars().first()
    if existing is not None:
        for field in (
            "date_mutation",
            "commune",
            "code_insee",
            "adresse",
            "latitude",
            "longitude",
            "type_bien",
            "surface_m2",
            "prix_eur",
            "prix_m2",
        ):
            value = getattr(vente, field)
            if value is not None:
                setattr(existing, field, value)
        session.add(existing)
        await session.commit()
        return False
    session.add(vente)
    await session.commit()
    return True


async def list_in_bbox(
    session: AsyncSession,
    *,
    code_insee: str | None = None,
    date_min: date | None = None,
    limit: int = 5000,
) -> list[VenteDvf]:
    statement = select(VenteDvf)
    if code_insee:
        statement = statement.where(VenteDvf.code_insee == code_insee)
    if date_min:
        statement = statement.where(VenteDvf.date_mutation >= date_min)
    statement = statement.order_by(VenteDvf.date_mutation.desc()).limit(limit)
    return list((await session.execute(statement)).scalars().all())
