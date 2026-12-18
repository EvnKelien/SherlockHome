"""The deterministic filter the daily veille applies: the criteria decide, nothing else."""

from dataclasses import dataclass

from db.models.critere import Critere
from db.models.zone import Zone

from worker.scrapers.ban import haversine_m
from worker.scrapers.http import AnnonceBrute


@dataclass
class FilterVerdict:
    accepted: bool
    reason: str = ""
    # None: the annonce does not say, which is never a rejection on its own.
    terrain_ok: bool | None = None


def matches_criteria(annonce: AnnonceBrute, critere: Critere) -> FilterVerdict:
    if annonce.type_bien and critere.type_bien and annonce.type_bien.lower() != critere.type_bien.lower():
        return FilterVerdict(False, f"type {annonce.type_bien} != {critere.type_bien}")
    if annonce.prix_eur is not None and annonce.prix_eur > critere.prix_max_eur:
        return FilterVerdict(False, f"prix {annonce.prix_eur} > {critere.prix_max_eur}")
    if annonce.surface_m2 is not None and annonce.surface_m2 < critere.surface_min_m2:
        return FilterVerdict(False, f"surface {annonce.surface_m2} < {critere.surface_min_m2}")
    if annonce.neuf and not critere.neuf_autorise:
        return FilterVerdict(False, "bien neuf")
    terrain_ok: bool | None = None
    if critere.terrain_min_m2 is not None:
        if annonce.terrain_m2 is not None:
            if annonce.terrain_m2 < critere.terrain_min_m2:
                return FilterVerdict(False, f"terrain {annonce.terrain_m2} < {critere.terrain_min_m2}")
            terrain_ok = True
        else:
            terrain_ok = None
    return FilterVerdict(True, terrain_ok=terrain_ok)


def matches_zones(annonce: AnnonceBrute, zones: list[Zone], *, annonce_lat: float | None = None,
                  annonce_lon: float | None = None) -> Zone | None:
    """The first active zone the annonce falls in, or None.

    A commune zone matches on the annonce's commune name; a rayon zone matches when the
    annonce's point is inside the disc. Without a point, a rayon zone matches on the
    commune name alone when the zone named it in its address, so an annonce the source
    only locates by commune is still kept "au mieux".
    """
    for zone in zones:
        if not zone.active:
            continue
        if zone.type_zone == "commune":
            if annonce.commune and zone.nom.lower() in annonce.commune.lower():
                return zone
        elif zone.type_zone == "rayon":
            if zone.latitude is not None and zone.longitude is not None and annonce_lat is not None and annonce_lon is not None:
                if haversine_m(zone.latitude, zone.longitude, annonce_lat, annonce_lon) <= (zone.rayon_m or 0):
                    return zone
            elif annonce.commune and zone.adresse and zone.adresse.lower() in annonce.commune.lower():
                return zone
    return None
