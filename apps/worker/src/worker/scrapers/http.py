"""Shared types and HTTP helpers for the scrapers."""

import asyncio
import re
from typing import Any

import httpx
from pydantic import BaseModel

USER_AGENT = (
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/120.0.0.0 Safari/537.36"
)

_NUMBER_RE = re.compile(r"[\d\s\u00a0.,]+")


class AnnonceBrute(BaseModel):
    """One annonce as a source's listing and detail pages describe it, before filtering."""

    reference_externe: str
    url: str
    titre: str = ""
    commune: str = ""
    type_bien: str = ""
    # None when the source does not say: the annonce stays "non précisé" on that field.
    prix_eur: int | None = None
    surface_m2: float | None = None
    terrain_m2: float | None = None
    nb_pieces: int | None = None
    neuf: bool = False
    adresse: str | None = None
    latitude: float | None = None
    longitude: float | None = None
    precision_geo: str | None = None


def parse_number(text: str) -> float | None:
    """The first number in a French-formatted string ("125,00 m²" -> 125.0)."""
    match = _NUMBER_RE.search(text)
    if match is None:
        return None
    raw = match.group(0).strip()
    raw = raw.replace(" ", "").replace("\u00a0", "")
    if "," in raw:
        raw = raw.replace(".", "").replace(",", ".")
    try:
        return float(raw)
    except ValueError:
        return None


async def fetch_html(url: str, *, timeout_s: float = 30.0) -> str:
    """GET a page as text; raises httpx.HTTPError on a network or status failure."""
    async with httpx.AsyncClient(
        follow_redirects=True, timeout=timeout_s, headers={"User-Agent": USER_AGENT}, http2=True
    ) as client:
        response = await client.get(url)
        response.raise_for_status()
        return response.text


async def fetch_json(url: str, *, timeout_s: float = 15.0) -> Any:
    async with httpx.AsyncClient(follow_redirects=True, timeout=timeout_s, headers={"User-Agent": USER_AGENT}) as client:
        response = await client.get(url)
        response.raise_for_status()
        return response.json()


async def fetch_all(urls: list[str], *, timeout_s: float = 30.0) -> list[str | BaseException]:
    """GET several pages concurrently; each result is the text or the exception raised."""
    async with httpx.AsyncClient(
        follow_redirects=True, timeout=timeout_s, headers={"User-Agent": USER_AGENT}, http2=True
    ) as client:

        async def one(url: str) -> str:
            response = await client.get(url)
            response.raise_for_status()
            return response.text

        return await asyncio.gather(*(one(url) for url in urls), return_exceptions=True)
