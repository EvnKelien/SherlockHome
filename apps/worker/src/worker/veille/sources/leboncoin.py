"""Leboncoin listing collector: finder search API per department, maisons for sale."""

from worker.veille.domain import AnnonceBrute, ResultatCollecte
from worker.veille.http import post_json
from worker.veille.sources._commun import collecte_protégée, commune_zones
from worker.veille.zone_geo import ZoneGeo

SEARCH_URL = "https://api.leboncoin.fr/finder/search"


def _payload(zone: ZoneGeo, criteres: dict[str, str]) -> dict:
    location: dict = {"department": (zone.code_insee or "")[:2]}
    if zone.code_insee:
        location["city"] = zone.code_insee
    budget_max = criteres.get("budget_max_eur")
    return {
        "filters": {
            "category": {"id": "9"},
            "enums": {"real_estate_type": ["2"], "immo_sell_type": ["old,new"]},
            "location": {"areas": {"0": location}},
            **({"ranges": {"price": {"max": int(budget_max)}}} if budget_max else {}),
        },
        "limit": 35,
        "offset": 0,
        "sort_by": "date",
    }


def _annonce(card: dict, zone: ZoneGeo) -> AnnonceBrute | None:
    identifiant = str(card.get("list_id") or "")
    attributes = {item.get("key"): item.get("value_label") or item.get("value") for item in (card.get("attributes") or [])}
    prix = attributes.get("price") or card.get("price") or (card.get("price_cents", 0) / 100)
    if not identifiant or not prix:
        return None
    location = card.get("location") or {}
    return AnnonceBrute(
        source="leboncoin",
        id_source=identifiant,
        titre=card.get("subject"),
        surface_m2=attributes.get("square"),
        terrain_m2=attributes.get("land_surface"),
        nb_pieces=attributes.get("rooms"),
        dpe=attributes.get("dpe_energy_rate") or (attributes.get("energy_rate") or {}).get("label")
        if isinstance(attributes.get("energy_rate"), dict)
        else attributes.get("dpe_energy_rate"),
        prix_eur=float(str(prix).replace(" ", "").replace(",", ".")),
        rue=location.get("street"),
        code_insee=zone.code_insee,
        ville=(location.get("city") or {}).get("label") if isinstance(location.get("city"), dict) else location.get("cityname"),
        url=f"https://www.leboncoin.fr/ad/ventes_immobilieres/{identifiant}.htm",
    )


async def _collecter(zones: list[ZoneGeo], criteres: dict[str, str]) -> list[AnnonceBrute]:
    annonces: list[AnnonceBrute] = []
    for zone in commune_zones(zones):
        data = await post_json(SEARCH_URL, _payload(zone, criteres))
        for card in data.get("ads") or []:
            annonce = _annonce(card, zone)
            if annonce:
                annonces.append(annonce)
    return annonces


async def collecter_leboncoin(zones: list[ZoneGeo], criteres: dict[str, str]) -> ResultatCollecte:
    return await collecte_protégée("leboncoin", lambda: _collecter(zones, criteres))
