"""SeLoger listing collector: search page per commune, listings read from the embedded state."""

import json
import re

from worker.veille.domain import AnnonceBrute, ResultatCollecte
from worker.veille.http import get_text
from worker.veille.sources._commun import collecte_protégée
from worker.veille.zone_geo import ZoneGeo

# SeLoger's search payload: maisons (types=1) for sale (projects=2,5), latest first.
SEARCH_URL = (
    "https://www.seloger.com/list.htm?types=1&projects=2,5&natures=1,2,4"
    "&priceMax={prix_max}&surfaceMin={surface_min}&roomsMin={pieces_min}"
    "&places=[{{ci:{code_insee}}}]&sort=d_date"
)


def _annonces_depuis_etat(data: dict) -> list[AnnonceBrute]:
    annonces = []
    cards = data.get("cards", {}).get("list") or data.get("cards") or []
    if not isinstance(cards, list):
        cards = []
    for card in cards:
        if not isinstance(card, dict):
            continue
        annonce = card.get("annonce") or {}
        prix = (annonce.get("prix") or {}).get("valeur") or annonce.get("prix")
        if not prix:
            continue
        id_source = str(annonce.get("idAnnonce") or annonce.get("id") or "")
        if not id_source:
            continue
        bien = annonce.get("bien") or {}
        images = (annonce.get("photos") or {}).get("url") or []
        annonces.append(
            AnnonceBrute(
                source="seloger",
                id_source=id_source,
                titre=annonce.get("titre"),
                surface_m2=bien.get("surface"),
                terrain_m2=bien.get("terrain"),
                nb_pieces=bien.get("nbPieces"),
                dpe=bien.get("dpe"),
                prix_eur=float(prix),
                rue=(annonce.get("adresse") or {}).get("nomVoie") if isinstance(annonce.get("adresse"), dict) else None,
                ville=(annonce.get("adresse") or {}).get("ville") if isinstance(annonce.get("adresse"), dict) else None,
                url=f"https://www.seloger.com/annonces/{id_source}.htm",
            )
        )
    return annonces


def _etat_initial(html: str) -> dict:
    match = re.search(r"window\.initialData\s*=\s*(\{.*?\});?\s*</script>", html, re.DOTALL)
    if match:
        return json.loads(match.group(1))
    raise ValueError("etat_initial_introuvable")


async def _collecter(zones: list[ZoneGeo], criteres: dict[str, str]) -> list[AnnonceBrute]:
    annonces: dict[str, AnnonceBrute] = {}
    for zone in zones:
        if not zone.code_insee:
            continue
        url = SEARCH_URL.format(
            prix_max=criteres.get("budget_max_eur", ""),
            surface_min=criteres.get("surface_min_m2", ""),
            pieces_min=criteres.get("pieces_min", ""),
            code_insee=zone.code_insee,
        )
        html = await get_text(url)
        for annonce in _annonces_depuis_etat(_etat_initial(html)):
            if annonce.code_insee is None:
                annonce.code_insee = zone.code_insee
            annonces[annonce.id_source] = annonce
    return list(annonces.values())


async def collecter_seloger(zones: list[ZoneGeo], criteres: dict[str, str]) -> ResultatCollecte:
    return await collecte_protégée("seloger", lambda: _collecter(zones, criteres))
