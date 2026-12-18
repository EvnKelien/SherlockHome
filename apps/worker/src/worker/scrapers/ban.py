"""Geocoding and distance helpers on the official BAN API (api-adresse.data.gouv.fr)."""

import math

import httpx

from .http import USER_AGENT

BAN_SEARCH_URL = "https://api-adresse.data.gouv.fr/search/"


async def geocode(query: str) -> tuple[float, float] | None:
    """The (latitude, longitude) of the best match for an address or commune, or None."""
    async with httpx.AsyncClient(timeout=15.0, headers={"User-Agent": USER_AGENT}) as client:
        response = await client.get(BAN_SEARCH_URL, params={"q": query, "limit": 1})
        response.raise_for_status()
        data = response.json()
    if not data.get("features"):
        return None
    coordinates = data["features"][0]["geometry"]["coordinates"]
    return coordinates[1], coordinates[0]


def haversine_m(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """The great-circle distance between two points, in metres."""
    radius = 6_371_000.0
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2) ** 2
    return 2 * radius * math.asin(math.sqrt(a))
