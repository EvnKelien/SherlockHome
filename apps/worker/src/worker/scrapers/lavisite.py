"""The scraper for lavisite.immo (agences La Visite, Angers).

The search page is a WordPress template whose listing is regular: one ``a.card_estate``
per annonce, with the type, surface, rooms, price and commune on the card, and the
terrain surface only on the detail page (``/bien/<reference>/``).
"""

import re

from bs4 import BeautifulSoup

from .http import AnnonceBrute, parse_number

_LABEL_TYPE_RE = re.compile(r"^(Achat|Location|Viager)$", re.IGNORECASE)
_PIECES_RE = re.compile(r"(\d+)\s*Pi[eè]ce", re.IGNORECASE)
_TERRAIN_RE = re.compile(r"Terrain\s*:?\s*([\d\s\u00a0.,]+)\s*m", re.IGNORECASE)


def parse_listing(html: str, *, base_url: str = "https://www.lavisite.immo") -> list[AnnonceBrute]:
    soup = BeautifulSoup(html, "lxml")
    annonces: list[AnnonceBrute] = []
    for card in soup.select("a.card_estate[href]"):
        url = str(card["href"])
        reference = url.rstrip("/").rsplit("/", 1)[-1] or url
        labels = [p.get_text(strip=True) for p in card.select(".card_estate--labels .label")]
        type_offre = next((label for label in labels if _LABEL_TYPE_RE.match(label)), "")
        type_bien = next(
            (label for label in labels if not _LABEL_TYPE_RE.match(label) and label), ""
        )
        if type_offre.lower() != "achat":
            continue
        prix_eur = None
        price_tag = card.select_one(".content--price")
        if price_tag and "/mois" not in price_tag.get_text():
            prix = parse_number(price_tag.get_text())
            prix_eur = int(prix) if prix is not None else None
        surface_m2 = None
        nb_pieces = None
        for info in card.select(".content--infos .text_icon"):
            text = info.get_text(" ", strip=True)
            if "m²" in text or "m2" in text.lower():
                surface_m2 = parse_number(text)
            else:
                pieces = _PIECES_RE.search(text)
                if pieces:
                    nb_pieces = int(pieces.group(1))
        commune = ""
        address = card.select_one("address")
        if address is not None:
            commune = address.get_text(" ", strip=True)
        titre = ""
        title_tag = card.select_one("h3")
        if title_tag is not None:
            titre = title_tag.get_text(" ", strip=True)
        annonces.append(
            AnnonceBrute(
                reference_externe=reference,
                url=url if url.startswith("http") else f"{base_url}{url}",
                titre=titre,
                commune=commune,
                type_bien=type_bien,
                prix_eur=prix_eur,
                surface_m2=surface_m2,
                nb_pieces=nb_pieces,
            )
        )
    return annonces


def parse_detail(html: str) -> dict[str, object]:
    """The fields the listing card lacks: the terrain surface and the neuf flag."""
    result: dict[str, object] = {}
    match = _TERRAIN_RE.search(html)
    if match:
        terrain = parse_number(match.group(1))
        if terrain is not None:
            result["terrain_m2"] = terrain
    soup = BeautifulSoup(html, "lxml")
    page_text = soup.get_text(" ", strip=True).lower()
    result["neuf"] = "bien neuf" in page_text or "construction neuve" in page_text
    return result
