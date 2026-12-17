"""Orpi agency-network collector: the SSR search page embeds its results as JSON.

The search route (`/recherche/`) accepts `transactions`, `realEstateTypes` and `locations`
as GET parameters and renders the results into a `<script id="estate-result-data">` blob —
no JavaScript needed, and agency sites are far less bot-protected than the portals.
"""

import re
from typing import Any

from worker.veille.domain import AnnonceBrute, ResultatCollecte
from worker.veille.http import get_text
from worker.veille.sources._commun import commune_zones, collecte_protégée, slug
from worker.veille.zone_geo import ZoneGeo

SEARCH_URL = "https://www.orpi.com/recherche/"
BLOB = re.compile(
    r'<script type="application/json" id="estate-result-data">(.*?)</script>', re.DOTALL
)
PAGE_SIZE = 500
PAGES_MAX = 3


def _blob(html: str) -> dict[str, Any]:
    match = BLOB.search(html)
    if not match:
        raise ValueError("résultats Orpi introuvables dans la page")
    return json_charges(match.group(1))


def json_charges(texte: str) -> dict[str, Any]:
    import json

    data = json.loads(texte)
    return data if isinstance(data, dict) else {}


def _annonce(item: dict[str, Any], zone: ZoneGeo) -> AnnonceBrute | None:
    # Maisons anciennes à acheter seulement: programmes neufs (project) et les autres
    # transactions (location, viager…) are out.
    if item.get("transaction") != "buy" or item.get("project") or item.get("type") != "maison":
        return None
    prix = item.get("price")
    if not prix:
        return None
    ville = item.get("city") or {}
    identifiant = str(item.get("id") or "")
    slug_annonce = str(item.get("slug") or "")
    if not identifiant or not slug_annonce:
        return None
    return AnnonceBrute(
        source="orpi",
        id_source=identifiant,
        titre=slug_annonce.replace("-", " "),
        type_bien="maison",
        surface_m2=item.get("surface"),
        terrain_m2=None,
        nb_pieces=int(item["nbRooms"]) if isinstance(item.get("nbRooms"), int) else None,
        prix_eur=float(prix),
        code_insee=str(ville.get("id")) if ville.get("id") else zone.code_insee,
        ville=ville.get("name") or zone.nom,
        lat=item.get("latitude"),
        lon=item.get("longitude"),
        url=f"https://www.orpi.com/annonce-vente-{slug_annonce}/",
    )


async def _collecter(zones: list[ZoneGeo]) -> list[AnnonceBrute]:
    annonces: dict[str, AnnonceBrute] = {}
    for zone in commune_zones(zones):
        for page in range(1, PAGES_MAX + 1):
            html = await get_text(
                SEARCH_URL,
                params={
                    "transactions": "buy",
                    "realEstateTypes": "maison",
                    "locations": slug(zone.nom),
                    "page": str(page),
                },
            )
            data = _blob(html)
            items = data.get("items") or []
            for item in items:
                annonce = _annonce(item, zone)
                if annonce:
                    annonces[annonce.id_source] = annonce
            total = data.get("count") or 0
            if not items or len(annonces) + page * PAGE_SIZE >= total:
                break
    return list(annonces.values())


async def collecter_orpi(zones: list[ZoneGeo]) -> ResultatCollecte:
    return await collecte_protégée("orpi", lambda: _collecter(zones))
