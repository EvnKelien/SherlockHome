"""The mortgage-rate collector.

Two sources, tried in order: the JSON endpoint ``TAUX_IMMOBILIER_URL`` when it is set
(``{"taux_15_ans": .., "taux_20_ans": .., "taux_25_ans": ..}``), then Meilleurtaux's
published barometer page, whose summary sentence reads "X % sur 15 ans, Y % sur 20 ans
et Z % sur 25 ans".
"""

import json
import re

from pydantic import BaseModel

from .http import fetch_html

BAROMETRE_URL = "https://www.meilleurtaux.com/credit-immobilier/barometre-des-taux.html"

_SUMMARY_RE = re.compile(
    r"(?P<taux_15>[\d]+[.,][\d]+)\s*%?\s*sur\s*15\s*ans.*?"
    r"(?P<taux_20>[\d]+[.,][\d]+)\s*%?\s*sur\s*20\s*ans.*?"
    r"(?:et\s*)?(?P<taux_25>[\d]+[.,][\d]+)\s*%?\s*sur\s*25\s*ans",
    re.DOTALL | re.IGNORECASE,
)


class TauxDuJour(BaseModel):
    taux_15_ans: float | None = None
    taux_20_ans: float | None = None
    taux_25_ans: float | None = None
    source: str


def parse_barometre(html: str) -> TauxDuJour | None:
    match = _SUMMARY_RE.search(html)
    if match is None:
        return None
    return TauxDuJour(
        taux_15_ans=float(match.group("taux_15").replace(",", ".")),
        taux_20_ans=float(match.group("taux_20").replace(",", ".")),
        taux_25_ans=float(match.group("taux_25").replace(",", ".")),
        source="meilleurtaux.com",
    )


async def collect_taux(taux_immobilier_url: str = "") -> TauxDuJour | None:
    if taux_immobilier_url:
        from .http import fetch_json

        data = await fetch_json(taux_immobilier_url)
        return TauxDuJour(
            taux_15_ans=data.get("taux_15_ans"),
            taux_20_ans=data.get("taux_20_ans"),
            taux_25_ans=data.get("taux_25_ans"),
            source=taux_immobilier_url,
        )
    html = await fetch_html(BAROMETRE_URL)
    return parse_barometre(html)


def dumps(value: object) -> str:
    return json.dumps(value, ensure_ascii=False)
