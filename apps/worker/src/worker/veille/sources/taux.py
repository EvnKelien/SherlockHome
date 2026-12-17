"""Bank-rate collector: one optional JSON endpoint the user configures (TAUX_IMMOBILIER_URL)."""

import os

from worker.veille.domain import ResultatTaux
from worker.veille.http import get_json


async def collecter_taux() -> ResultatTaux:
    url = os.environ.get("TAUX_IMMOBILIER_URL", "")
    if not url:
        return ResultatTaux(note="taux_non_configures")
    try:
        data = await get_json(url)
    except Exception as exc:  # noqa: BLE001 - les taux manquants ne doivent pas casser le run
        return ResultatTaux(note=f"taux_indisponibles: {type(exc).__name__}")

    def _taux(cle: str) -> float | None:
        valeur = data.get(cle)
        try:
            return float(valeur) if valeur is not None else None
        except (TypeError, ValueError):
            return None

    return ResultatTaux(
        taux_15_ans=_taux("taux_15_ans"),
        taux_20_ans=_taux("taux_20_ans"),
        taux_25_ans=_taux("taux_25_ans"),
    )
