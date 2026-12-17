"""DVF collector: per-department gzipped CSVs from files.data.gouv.fr, filtered to the zones."""

import csv
import io
from datetime import date

from worker.veille.domain import ResultatDvf, VenteBrute
from worker.veille.http import get_gzip_text
from worker.veille.zone_geo import ZoneGeo

DVF_BASE_URL = "https://files.data.gouv.fr/geo-dvf/latest/csv"
NATURES_VENTE = ("Vente", "Vente en l'état futur d'achèvement")


def _departments(zones: list[ZoneGeo]) -> set[str]:
    return {(zone.code_insee or "")[:2] for zone in zones if zone.code_insee and len(zone.code_insee) >= 2}


def _dans_une_zone(row: dict, zones: list[ZoneGeo]) -> bool:
    insee = (row.get("code_commune") or "").strip()
    for zone in zones:
        if zone.type_zone == "commune":
            if insee and insee == zone.code_insee:
                return True
            continue
        if zone.lat is None or zone.lon is None or zone.rayon_km is None:
            continue
        try:
            lat, lon = float(row["latitude"]), float(row["longitude"])
        except (TypeError, ValueError, KeyError):
            continue
        if _distance_km(zone.lat, zone.lon, lat, lon) <= zone.rayon_km:
            return True
    return False


def _distance_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    from math import asin, cos, radians, sin, sqrt

    phi1, phi2 = radians(lat1), radians(lat2)
    dphi, dlambda = radians(lat2 - lat1), radians(lon2 - lon1)
    a = sin(dphi / 2) ** 2 + cos(phi1) * cos(phi2) * sin(dlambda / 2) ** 2
    return 2 * 6371.0 * asin(sqrt(a))


def _vente(row: dict) -> VenteBrute | None:
    if (row.get("nature_mutation") or "") not in NATURES_VENTE:
        return None
    if (row.get("type_local") or "") != "Maison":
        return None
    if not row.get("valeur_fonciere") or not row.get("date_mutation"):
        return None
    try:
        prix = float(row["valeur_fonciere"])
    except ValueError:
        return None

    def _float(key: str) -> float | None:
        try:
            return float(row[key]) if row.get(key) else None
        except ValueError:
            return None

    surface_batie = _float("surface_reelle_bati")
    surface_terrain = _float("surface_terrain")
    pieces = int(row["nombre_pieces_principales"]) if row.get("nombre_pieces_principales") else None
    rue = " ".join(
        part
        for part in (
            row.get("adresse_numero"),
            row.get("adresse_suffixe"),
            row.get("adresse_nom_voie"),
        )
        if part
    ).strip() or None
    lat, lon = _float("latitude"), _float("longitude")
    return VenteBrute(
        id_mutation=(row.get("id_mutation") or "").strip() or None,
        date_mutation=row["date_mutation"],
        type_bien="maison",
        surface_batie_m2=surface_batie,
        surface_terrain_m2=surface_terrain,
        nb_pieces=pieces,
        prix_eur=prix,
        rue=rue,
        code_insee=(row.get("code_commune") or "").strip() or None,
        ville=(row.get("nom_commune") or "").strip() or None,
        lat=lat,
        lon=lon,
    )


async def _collecter(zones: list[ZoneGeo]) -> list[VenteBrute]:
    annee_courante = date.today().year
    annees = [annee_courante, annee_courante - 1]
    ventes: dict[str, VenteBrute] = {}
    echecs: list[str] = []
    for annee in annees:
        for departement in sorted(_departments(zones)):
            url = f"{DVF_BASE_URL}/{annee}/departements/{departement}.csv.gz"
            # The current year's dataset is only published mid next year; a missing file
            # means "not out yet", not "no sales" — skip it and keep the other years.
            try:
                texte = await get_gzip_text(url)
            except Exception as exc:  # noqa: BLE001 - one missing file, not the whole source
                echecs.append(f"{annee}/{departement}: {exc}"[:120])
                continue
            reader = csv.DictReader(io.StringIO(texte))
            for row in reader:
                vente = _vente(row)
                if vente is None or not _dans_une_zone(row, zones):
                    continue
                cle = vente.id_mutation or f"{vente.rue}-{vente.date_mutation}-{vente.prix_eur}"
                ventes.setdefault(cle, vente)
    if not ventes and echecs:
        raise RuntimeError("; ".join(echecs)[:300])
    return list(ventes.values())


async def collecter_dvf(zones: list[ZoneGeo]) -> ResultatDvf:
    import structlog

    logger = structlog.get_logger("veille.sources")
    try:
        ventes = await _collecter(zones)
        return ResultatDvf(ventes=ventes)
    except Exception as exc:  # noqa: BLE001 - DVF indisponible ne doit pas casser le run
        logger.warning("dvf_en_echec", erreur=str(exc)[:300])
        return ResultatDvf(erreur=f"{type(exc).__name__}: {exc}"[:300])
