"""PAP listing collector: HTML search per commune, listings read from the page's JSON-LD."""

from worker.veille.domain import AnnonceBrute, ResultatCollecte
from worker.veille.http import get_text
from worker.veille.sources._commun import commune_zones, collecte_protégée, json_ld_blocks, slug
from worker.veille.zone_geo import ZoneGeo


def _annonce_depuis_ld(item: dict, zone: ZoneGeo) -> AnnonceBrute | None:
    if item.get("@type") not in ("Product", "SingleFamilyResidence", "House"):
        return None
    offers = item.get("offers") or {}
    prix = offers.get("price") or item.get("price")
    if not prix:
        return None
    adresse = item.get("address") or {}
    floor_size = item.get("floorSize")
    rooms = item.get("numberOfRooms")
    identifiant = str(item.get("url") or item.get("sku") or f"{zone.code_insee}-{prix}")
    return AnnonceBrute(
        source="pap",
        id_source=identifiant[:200],
        titre=item.get("name"),
        surface_m2=floor_size.get("value") if isinstance(floor_size, dict) else None,
        nb_pieces=rooms if isinstance(rooms, int) else None,
        prix_eur=float(prix),
        rue=adresse.get("streetAddress"),
        code_insee=zone.code_insee,
        ville=adresse.get("addressLocality") or zone.nom,
        url=item.get("url"),
    )


async def _collecter(zones: list[ZoneGeo]) -> list[AnnonceBrute]:
    annonces: dict[str, AnnonceBrute] = {}
    for zone in commune_zones(zones):
        html = await get_text(f"https://www.pap.fr/annonce/ventes-maison-{slug(zone.nom)}")
        for item in json_ld_blocks(html):
            annonce = _annonce_depuis_ld(item, zone)
            if annonce:
                annonces[annonce.id_source] = annonce
    return list(annonces.values())


async def collecter_pap(zones: list[ZoneGeo]) -> ResultatCollecte:
    return await collecte_protégée("pap", lambda: _collecter(zones))
