"""Import of listings the buyer pastes as links, one URL per line."""

from fastapi import APIRouter
from pydantic import BaseModel, Field

router = APIRouter(tags=["import"])


class DemandeImport(BaseModel):
    urls: list[str] = Field(min_length=1, max_length=20)


class ResultatUrl(BaseModel):
    url: str
    ok: bool
    detail: str | None = None


class ResultatImport(BaseModel):
    resultats: list[ResultatUrl]
    nouveautes: int
    baisses_prix: int
    hausses_prix: int


@router.post("", operation_id="importer_annonces")
async def importer_annonces(demande: DemandeImport) -> ResultatImport:
    from worker.veille.domain import ResultatCollecte
    from worker.veille.import_url import importer_url
    from worker.veille.store import geocoder_annonces, integrer_annonces

    resultats: list[ResultatUrl] = []
    annonces = []
    for url in demande.urls:
        url_propre = url.strip()
        if not url_propre:
            continue
        try:
            annonces.append(await importer_url(url_propre))
            resultats.append(ResultatUrl(url=url_propre, ok=True))
        except Exception as exc:  # noqa: BLE001 - one bad link must not fail the batch
            resultats.append(ResultatUrl(url=url_propre, ok=False, detail=f"{exc}"[:300]))

    resume = await integrer_annonces(
        [ResultatCollecte(source="import", annonces=await geocoder_annonces(annonces))]
    )
    return ResultatImport(
        resultats=resultats,
        nouveautes=resume.nouveautes,
        baisses_prix=resume.baisses_prix,
        hausses_prix=resume.hausses_prix,
    )
