"""Shared helpers for the listing-source adapters."""

import re
from collections.abc import Awaitable, Callable
from typing import Any

from worker.veille.domain import AnnonceBrute, ResultatCollecte
from worker.veille.zone_geo import ZoneGeo


def commune_zones(zones: list[ZoneGeo]) -> list[ZoneGeo]:
    return [zone for zone in zones if zone.type_zone == "commune" and zone.code_insee]


def slug(texte: str) -> str:
    texte = texte.lower().strip()
    texte = re.sub(r"[éèêë]", "e", texte)
    texte = re.sub(r"[àâä]", "a", texte)
    texte = re.sub(r"[îï]", "i", texte)
    texte = re.sub(r"[ôö]", "o", texte)
    texte = re.sub(r"[ûü]", "u", texte)
    texte = re.sub(r"[ç]", "c", texte)
    texte = re.sub(r"[^a-z0-9]+", "-", texte)
    return re.sub(r"-+", "-", texte).strip("-")


def json_ld_blocks(html: str) -> list[dict[str, Any]]:
    """Parse the JSON-LD blocks of an HTML page, tolerating malformed ones."""
    import json

    blocks: list[dict[str, Any]] = []
    for match in re.finditer(
        r'<script[^>]*type="application/ld\+json"[^>]*>(.*?)</script>', html, re.DOTALL | re.IGNORECASE
    ):
        try:
            data = json.loads(match.group(1))
        except ValueError:
            continue
        items = data if isinstance(data, list) else [data]
        blocks.extend(item for item in items if isinstance(item, dict))
    return blocks


async def collecte_protégée(
    source: str, collecte: Callable[[], Awaitable[list[AnnonceBrute]]]
) -> ResultatCollecte:
    """Run one source adapter; any failure degrades to a health error, never a failed run."""
    import structlog

    logger = structlog.get_logger("veille.sources")
    try:
        annonces = await collecte()
        return ResultatCollecte(source=source, annonces=annonces)
    except Exception as exc:  # noqa: BLE001 - one bad source must not fail the run
        logger.warning("source_en_echec", source=source, erreur=str(exc)[:300])
        return ResultatCollecte(source=source, erreur=f"{type(exc).__name__}: {exc}"[:300])
