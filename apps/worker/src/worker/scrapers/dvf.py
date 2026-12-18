"""The DVF collector: real sales from the official geo-dvf open data.

For each watched commune's INSEE code, the collector downloads the commune's CSV of the
latest year (``https://files.data.gouv.fr/geo-dvf/latest/csv/<year>/communes/<dept>/<insee>.csv``)
and turns each house-sale mutation into a VenteDvf row. The dataset updates every few
months: the collector skips a commune whose CSV it already imported this month.
"""

import csv
import io
from datetime import date

from .http import USER_AGENT

DVF_BASE_URL = "https://files.data.gouv.fr/geo-dvf/latest/csv"


async def fetch_commune_csv(year: int, code_insee: str) -> str:
    import httpx

    url = f"{DVF_BASE_URL}/{year}/communes/{code_insee[:2]}/{code_insee}.csv"
    async with httpx.AsyncClient(follow_redirects=True, timeout=120.0, headers={"User-Agent": USER_AGENT}) as client:
        response = await client.get(url)
        response.raise_for_status()
        return response.text


def parse_commune_csv(csv_text: str, *, code_insee: str, source_dvf: str) -> list[dict[str, object]]:
    """One VenteDvf-shaped dict per house-sale mutation, or empty when the CSV holds none.

    geo-dvf writes one row per parcelle of a mutation: the mutation-level fields repeat
    on every row, so the parser keeps one row per id_mutation, preferring a Maison row.
    """
    reader = csv.DictReader(io.StringIO(csv_text))
    best: dict[str, dict[str, object]] = {}
    surfaces: dict[str, float] = {}
    for row in reader:
        if row.get("nature_mutation") not in ("Vente", "Vente en l'état futur d'achèvement"):
            continue
        mutation_id = (row.get("id_mutation") or "").strip()
        if not mutation_id:
            continue
        type_local = (row.get("type_local") or "").strip()
        if type_local and type_local != "Maison":
            continue
        try:
            surface = float(row["surface_reelle_bati"]) if row.get("surface_reelle_bati") else None
        except ValueError:
            surface = None
        try:
            terrain = float(row["surface_terrain"]) if row.get("surface_terrain") else None
        except ValueError:
            terrain = None
        try:
            prix = int(float(row["valeur_fonciere"])) if row.get("valeur_fonciere") else None
        except ValueError:
            prix = None
        if surface is None or not surface or prix is None:
            continue
        candidate = {
            "id_mutation": mutation_id,
            "source_dvf": source_dvf,
            "date_mutation": _parse_date(row.get("date_mutation")),
            "commune": (row.get("nom_commune") or "").strip(),
            "code_insee": (row.get("code_commune") or code_insee).strip(),
            "adresse": " ".join(
                part for part in ((row.get("adresse_numero") or "").strip(), (row.get("adresse_nom_voie") or "").strip()) if part
            ),
            "latitude": _parse_float(row.get("latitude")),
            "longitude": _parse_float(row.get("longitude")),
            "type_bien": type_local or "Maison",
            "surface_m2": surface,
            "prix_eur": prix,
            "prix_m2": round(prix / surface, 2),
            "terrain_m2": terrain,
        }
        surface = float(candidate["surface_m2"] or 0)
        previous_surface = surfaces.get(mutation_id)
        if previous_surface is None or surface > previous_surface:
            best[mutation_id] = candidate
            surfaces[mutation_id] = surface
    return [
        {key: value for key, value in sale.items() if value is not None or key in ("latitude", "longitude", "terrain_m2")}
        for sale in best.values()
    ]


def _parse_date(raw: str | None) -> date | None:
    if not raw:
        return None
    try:
        return date.fromisoformat(raw.strip())
    except ValueError:
        return None


def _parse_float(raw: str | None) -> float | None:
    if not raw:
        return None
    try:
        return float(raw)
    except ValueError:
        return None
