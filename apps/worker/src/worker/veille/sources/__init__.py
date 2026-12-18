"""Listing-source registry: one adapter per site, all best effort."""

from worker.veille.domain import ResultatCollecte
from worker.veille.sources.agences import collecter_agences
from worker.veille.sources.bienici import collecter_bienici
from worker.veille.sources.leboncoin import collecter_leboncoin
from worker.veille.sources.orpi import collecter_orpi
from worker.veille.sources.pap import collecter_pap
from worker.veille.sources.seloger import collecter_seloger
from worker.veille.zone_geo import ZoneGeo

SOURCES_ANNONCES = ("seloger", "leboncoin", "pap", "bienici", "orpi", "agences")


async def collecter_annonces(
    zones: list[ZoneGeo], criteres: dict[str, str]
) -> dict[str, ResultatCollecte]:
    results = {
        "seloger": await collecter_seloger(zones, criteres),
        "leboncoin": await collecter_leboncoin(zones, criteres),
        "pap": await collecter_pap(zones),
        "bienici": await collecter_bienici(zones, criteres),
        "orpi": await collecter_orpi(zones),
        "agences": await collecter_agences(zones),
    }
    return results
