"""Watch zones: list, create (commune or address+radius), deactivate."""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from sqlmodel import select

from db.models.zone import Zone

from ._deps import SessionDep

router = APIRouter(tags=["zones"])


class ZoneLecture(BaseModel):
    id: int
    nom: str
    type_zone: str
    code_insee: str | None
    adresse: str | None
    lat: float | None
    lon: float | None
    rayon_km: float | None
    active: bool


class ZoneCreation(BaseModel):
    nom: str = Field(min_length=1, max_length=100)
    type_zone: str = Field(pattern="^(commune|rayon)$")
    code_insee: str | None = None
    adresse: str | None = None
    rayon_km: float | None = Field(default=None, gt=0, le=100)


@router.get("", operation_id="lister_zones")
async def lister_zones(session: SessionDep) -> list[ZoneLecture]:
    zones = (await session.execute(select(Zone).order_by(Zone.nom))).scalars().all()
    return [
        ZoneLecture(
            id=zone.id or 0,
            nom=zone.nom,
            type_zone=zone.type_zone,
            code_insee=zone.code_insee,
            adresse=zone.adresse,
            lat=zone.lat,
            lon=zone.lon,
            rayon_km=zone.rayon_km,
            active=zone.active,
        )
        for zone in zones
    ]


@router.post("", operation_id="creer_zone", status_code=201)
async def creer_zone(donnees: ZoneCreation, session: SessionDep) -> ZoneLecture:
    from worker.veille.geocoding import geocode_zone

    lat = lon = None
    code_insee = donnees.code_insee
    if donnees.type_zone == "rayon":
        if not donnees.adresse or not donnees.rayon_km:
            raise HTTPException(422, "une zone rayon exige une adresse et un rayon en km")
        resultat = await geocode_zone(None, donnees.adresse)
        if resultat is None:
            raise HTTPException(422, f"adresse introuvable dans la BAN: {donnees.adresse}")
        lat, lon = resultat["lat"], resultat["lon"]
        code_insee = code_insee or resultat["code_insee"]
    else:
        resultat = await geocode_zone(donnees.nom, None)
        if code_insee and resultat:
            lat, lon = resultat["lat"], resultat["lon"]
        elif resultat:
            code_insee = code_insee or resultat["code_insee"]
            lat, lon = resultat["lat"], resultat["lon"]

    existante = (
        await session.execute(select(Zone).where(Zone.nom == donnees.nom))
    ).scalars().first()
    if existante is not None:
        raise HTTPException(409, f"une zone nommée {donnees.nom!r} existe déjà")

    zone = Zone(
        nom=donnees.nom,
        type_zone=donnees.type_zone,
        code_insee=code_insee,
        adresse=donnees.adresse,
        lat=lat,
        lon=lon,
        rayon_km=donnees.rayon_km,
    )
    session.add(zone)
    await session.commit()
    await session.refresh(zone)
    return ZoneLecture(
        id=zone.id or 0,
        nom=zone.nom,
        type_zone=zone.type_zone,
        code_insee=zone.code_insee,
        adresse=zone.adresse,
        lat=zone.lat,
        lon=zone.lon,
        rayon_km=zone.rayon_km,
        active=zone.active,
    )


@router.delete("/{zone_id}", operation_id="supprimer_zone", status_code=204)
async def supprimer_zone(zone_id: int, session: SessionDep) -> None:
    zone = (await session.execute(select(Zone).where(Zone.id == zone_id))).scalars().first()
    if zone is None:
        raise HTTPException(404, "zone inconnue")
    await session.delete(zone)
    await session.commit()
