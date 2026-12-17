"""Import a listing the buyer pasted as a link (favourites from their own accounts).

One URL in, one listing out: the page is fetched with browser-like headers, its JSON-LD
(then its OpenGraph/meta tags) parsed for price, surface, rooms and address, and the
result flows through the same store as the daily collectors — fingerprint dedup,
price history, BAN geocoding.
"""

import re
from typing import Any
from urllib.parse import urlparse

from worker.veille.domain import AnnonceBrute
from worker.veille.http import get_text
from worker.veille.sources._commun import json_ld_blocks

SOURCES_HÔTE = {
    "seloger.com": "seloger",
    "leboncoin.fr": "leboncoin",
    "pap.fr": "pap",
    "bienici.com": "bienici",
}

TYPES_LD_BIEN = (
    "Product",
    "SingleFamilyResidence",
    "House",
    "Apartment",
    "RealEstateListing",
    "Offer",
)

_META_PRIX = re.compile(
    r'<meta[^>]+(?:itemprop=["\']price["\']|property=["\']product:price:amount["\'])'
    r'[^>]+content=["\']([\d\s.,]+)',
    re.IGNORECASE,
)
_META_PRIX_INVERSE = re.compile(
    r'<meta[^>]+content=["\']([\d\s.,]+)["\'][^>]+'
    r'(?:itemprop=["\']price["\']|property=["\']product:price:amount["\'])',
    re.IGNORECASE,
)
_SURFACE_TITRE = re.compile(r"(\d{2,4}(?:[.,]\d)?)\s*m²", re.IGNORECASE)

# The buyer only wants existing houses to renovate or buy: new-build (VEFA, programmes) is out.
_NEUF = re.compile(r"/(?:neuf|programme|vefa)[-/]|/neuf\b", re.IGNORECASE)


def refuser_neuf(url: str) -> None:
    if _NEUF.search(urlparse(url).path):
        raise ValueError("annonce de neuf/programme ignorée (maisons anciennes uniquement)")


def source_depuis_url(url: str) -> str:
    hôte = (urlparse(url).hostname or "").lower()
    for suffixe, source in SOURCES_HÔTE.items():
        if hôte == suffixe or hôte.endswith(f".{suffixe}"):
            return source
    raise ValueError(f"site non pris en charge: {hôte or url} (attendu: SeLoger, Leboncoin, PAP ou Bien'ici)")


def id_depuis_url(url: str) -> str:
    groupes = re.findall(r"\d{5,}", url)
    if not groupes:
        raise ValueError(f"identifiant d'annonce introuvable dans l'URL: {url}")
    return groupes[-1]


def _premier_nombre(valeur: Any) -> float | None:
    if isinstance(valeur, bool) or valeur is None:
        return None
    if isinstance(valeur, (int, float)):
        return float(valeur)
    chiffres = re.findall(r"\d[\d\s.,]*", str(valeur))
    if not chiffres:
        return None
    return float(chiffres[0].replace("\u00a0", "").replace(" ", "").replace(",", "."))


def _annonce_depuis_ld(item: dict[str, Any], url: str) -> AnnonceBrute | None:
    if item.get("@type") not in TYPES_LD_BIEN:
        return None
    offers = item.get("offers") or {}
    offers = offers[0] if isinstance(offers, list) and offers else offers
    prix = _premier_nombre(offers.get("price") if isinstance(offers, dict) else None)
    prix = prix or _premier_nombre(item.get("price"))
    if not prix or prix <= 0:
        return None
    adresse = item.get("address") or {}
    adresse = adresse[0] if isinstance(adresse, list) and adresse else adresse
    adresse = adresse if isinstance(adresse, dict) else {}
    floor_size = item.get("floorSize")
    geo = item.get("geo") or {}
    surface = _premier_nombre(floor_size.get("value") if isinstance(floor_size, dict) else floor_size)
    return AnnonceBrute(
        source=source_depuis_url(url),
        id_source=id_depuis_url(url),
        titre=item.get("name"),
        surface_m2=surface,
        nb_pieces=int(item["numberOfRooms"]) if isinstance(item.get("numberOfRooms"), int) else None,
        prix_eur=prix,
        rue=adresse.get("streetAddress"),
        code_insee=None,
        ville=adresse.get("addressLocality"),
        lat=_premier_nombre(geo.get("latitude")) if isinstance(geo, dict) else None,
        lon=_premier_nombre(geo.get("longitude")) if isinstance(geo, dict) else None,
        url=url,
    )


def _meta(html: str, propriete: str) -> str | None:
    motif = re.compile(
        rf'<meta[^>]+(?:property|name)=["\']{re.escape(propriete)}["\'][^>]+content=["\']([^"\']+)',
        re.IGNORECASE,
    )
    match = motif.search(html)
    if match:
        return match.group(1)
    inverse = re.compile(
        rf'<meta[^>]+content=["\']([^"\']+)["\'][^>]+(?:property|name)=["\']{re.escape(propriete)}["\']',
        re.IGNORECASE,
    )
    match = inverse.search(html)
    return match.group(1) if match else None


def _annonce_depuis_meta(html: str, url: str) -> AnnonceBrute | None:
    titre = _meta(html, "og:title")
    brut_prix = None
    match_meta = _META_PRIX.search(html) or _META_PRIX_INVERSE.search(html)
    if match_meta:
        brut_prix = match_meta.group(1)
    prix = _premier_nombre(brut_prix)
    if not prix or prix <= 0:
        return None
    surface = _premier_nombre(_meta(html, "og:floorSize")) or None
    if surface is None and titre:
        match_surface = _SURFACE_TITRE.search(titre)
        surface = _premier_nombre(match_surface.group(1)) if match_surface else None
    return AnnonceBrute(
        source=source_depuis_url(url),
        id_source=id_depuis_url(url),
        titre=titre,
        surface_m2=surface,
        prix_eur=prix,
        url=url,
    )


def annonce_depuis_html(html: str, url: str) -> AnnonceBrute:
    """Parse a listing page's HTML; raises when no usable price can be read."""
    candidats = [item for item in json_ld_blocks(html) if item.get("@type") in TYPES_LD_BIEN]
    for item in sorted(candidats, key=lambda i: i.get("@type") != "Product"):
        annonce = _annonce_depuis_ld(item, url)
        if annonce:
            return annonce
    annonce = _annonce_depuis_meta(html, url)
    if annonce:
        return annonce
    raise ValueError(
        "annonce illisible dans la page (prix introuvable) — la page exige peut-être JavaScript"
    )


async def importer_url(url: str) -> AnnonceBrute:
    source_depuis_url(url)  # reject unsupported sites before fetching anything
    refuser_neuf(url)
    html = await get_text(url)
    return annonce_depuis_html(html, url)
