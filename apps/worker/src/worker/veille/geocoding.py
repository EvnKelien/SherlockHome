"""Geocoding through the BAN (api-adresse.data.gouv.fr), the only address authority we use."""

from typing import Any

from worker.veille.http import get_json

BAN_SEARCH_URL = "https://api-adresse.data.gouv.fr/search/"


def _feature_to_adresse(feature: dict[str, Any]) -> dict[str, Any] | None:
    properties = feature.get("properties") or {}
    geometry = feature.get("geometry") or {}
    coordinates = geometry.get("coordinates") or [None, None]
    if coordinates[0] is None:
        return None
    return {
        "label": properties.get("label"),
        "rue": properties.get("name"),
        "ville": properties.get("city"),
        "code_insee": properties.get("citycode"),
        "code_postal": properties.get("postcode"),
        "lat": coordinates[1],
        "lon": coordinates[0],
    }


async def geocode(query: str, *, type: str | None = None) -> dict[str, Any] | None:
    """Geocode a free-form French address or commune; None when the BAN has no match."""
    params: dict[str, Any] = {"q": query, "limit": 1, "autocomplete": "0"}
    if type:
        params["type"] = type
    data = await get_json(BAN_SEARCH_URL, params=params)
    features = data.get("features") or []
    if not features:
        return None
    return _feature_to_adresse(features[0])


async def geocode_zone(commune: str | None, adresse: str | None) -> dict[str, Any] | None:
    """Geocode a zone: the address when there is one, else the commune itself."""
    if adresse:
        result = await geocode(adresse)
        if result:
            return result
    if commune:
        return await geocode(commune)
    return None
