"""The scraper for ladresse.com (agences l'Adresse).

The search page lists ``a.bien`` cards with the data-id reference, price, type, surface
and rooms; the terrain surface is on the detail page. The search paginates with ``?page=N``.
"""

import re

from bs4 import BeautifulSoup

from .http import AnnonceBrute, parse_number

_PIECES_RE = re.compile(r"(\d+)\s*pi[eè]ce", re.IGNORECASE)
_SURFACE_RE = re.compile(r"([\d\s\u00a0.,]+)\s*m(?:²|2|&sup2;)", re.IGNORECASE)
_TERRAIN_RE = re.compile(r"Terrain\s*:?\s*([\d\s\u00a0.,]+)\s*m(?:²|2)", re.IGNORECASE)
_COMMUNE_RE = re.compile(r"^\s*(.+?)\s*\(\d+\)\s*$")


def parse_listing(html: str, *, base_url: str = "https://www.ladresse.com") -> list[AnnonceBrute]:
    soup = BeautifulSoup(html, "lxml")
    annonces: list[AnnonceBrute] = []
    for card in soup.select("a.bien[data-id]"):
        reference = str(card["data-id"])
        url = str(card.get("href") or "")
        if not url:
            continue
        commune = ""
        geo = card.select_one(".bien-geo")
        if geo is not None:
            match = _COMMUNE_RE.match(geo.get_text(" ", strip=True))
            if match:
                commune = match.group(1)
        type_bien = ""
        type_tag = card.select_one(".bien-type")
        if type_tag is not None:
            type_bien = type_tag.get_text(" ", strip=True)
        prix_eur = None
        prix_tag = card.select_one(".bien-prix")
        if prix_tag is not None:
            prix = parse_number(prix_tag.get_text())
            prix_eur = int(prix) if prix is not None else None
        surface_m2 = None
        nb_pieces = None
        highlight = card.select_one(".bien-description .highlight") or card.select_one(".bien-description")
        if highlight is not None:
            pieces = _PIECES_RE.search(highlight.get_text(" ", strip=True))
            if pieces:
                nb_pieces = int(pieces.group(1))
            surface_match = _SURFACE_RE.search(highlight.get_text(" ", strip=True))
            if surface_match:
                surface = parse_number(surface_match.group(1))
                if surface is not None:
                    surface_m2 = surface
        annonces.append(
            AnnonceBrute(
                reference_externe=reference,
                url=url if url.startswith("http") else f"{base_url}{url}",
                commune=commune,
                type_bien=type_bien,
                prix_eur=prix_eur,
                surface_m2=surface_m2,
                nb_pieces=nb_pieces,
            )
        )
    return annonces


def parse_detail(html: str) -> dict[str, object]:
    """The fields the listing card lacks: terrain, neuf, and the annonce's own title."""
    result: dict[str, object] = {}
    match = _TERRAIN_RE.search(html)
    if match:
        terrain = parse_number(match.group(1))
        if terrain is not None:
            result["terrain_m2"] = terrain
    soup = BeautifulSoup(html, "lxml")
    title_tag = soup.select_one("h1")
    if title_tag is not None:
        result["titre"] = title_tag.get_text(" ", strip=True)
    page_text = soup.get_text(" ", strip=True).lower()
    result["neuf"] = "bien neuf" in page_text or ("loi pinel" in page_text and "neuf" in page_text)
    return result
