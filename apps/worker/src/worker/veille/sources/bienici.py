"""Bien'ici listing collector: search API per commune, maisons for sale."""

from worker.veille.domain import AnnonceBrute, ResultatCollecte
from worker.veille.http import get_json
from worker.veille.sources._commun import collecte_protégée, commune_zones
from worker.veille.zone_geo import ZoneGeo

SEARCH_URL = "https://www.bienici.com/api/search"


def _query(zone: ZoneGeo, criteres: dict[str, str]) -> dict:
    filters = {
        "realEstateTypeIds": ["Maison"],
        "transactionType": "vente",
        "location": {"inseeCodes": [zone.code_insee or ""]},
        "sortBy": "date",
    }
    if criteres.get("budget_max_eur"):
        filters["price"] = {"max": int(criteres["budget_max_eur"])}
    if criteres.get("surface_min_m2"):
        filters["surface"] = {"min": int(criteres["surface_min_m2"])}
    return {"filters": filters, "page": 1, "pageSize": 50}


def _annonce(item: dict, zone: ZoneGeo) -> AnnonceBrute | None:
    identifiant = str(item.get("id") or "")
    if not identifiant:
        return None
    prix = item.get("price")
    if not prix:
        return None
    address = item.get("address") or {}
    return AnnonceBrute(
        source="bienici",
        id_source=identifiant,
        titre=item.get("title"),
        surface_m2=item.get("surface"),
        terrain_m2=item.get("landSurface"),
        nb_pieces=item.get("rooms"),
        dpe=item.get("energyClass"),
        prix_eur=float(prix),
        rue=address.get("street"),
        code_insee=address.get("inseeCode") or zone.code_insee,
        ville=address.get("city") or zone.nom,
        url=f"https://www.bienici.com/annonce/{identifiant}",
    )


async def _collecter(zones: list[ZoneGeo], criteres: dict[str, str]) -> list[AnnonceBrute]:
    annonces: list[AnnonceBrute] = []
    for zone in commune_zones(zones):
        data = await get_json(SEARCH_URL, params={"filters": str(_query(zone, criteres))})
        for item in data.get("realEstateAds") or []:
            annonce = _annonce(item, zone)
            if annonce:
                annonces.append(annonce)
    return annonces


async def collecter_bienici(zones: list[ZoneGeo], criteres: dict[str, str]) -> ResultatCollecte:
    return await collecte_protégée("bienici", lambda: _collecter(zones, criteres))
