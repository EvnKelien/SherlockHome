"""The daily veille workflow: collect, filter, geolocate, historize, email.

Runs every morning on a schedule, or on demand from the dashboard. Every step that
touches the network or the database is an activity; the workflow body only sequences
them, so a crash mid-run retries the step, never the whole run.

A dry run does everything but write: it reports what a real run would have collected.
"""

import json
from datetime import date, datetime, timedelta, timezone

import mistralai.workflows as workflows
import structlog
from pydantic import BaseModel, Field

from db.accessors.annonce import create_or_update, mark_missing_inactive
from db.accessors.collecte_run import create as create_run, finish as finish_run
from db.accessors.critere import get_critere
from db.accessors.historique_prix import record_price
from db.accessors.source import list_sources, record_collect_state
from db.accessors.taux_pret import upsert as upsert_taux
from db.accessors.zone import list_zones
from db import get_session_maker
from env.veille import env as veille_env

from worker.email import send_email
from worker.filtrage import matches_criteria, matches_zones
from worker.scrapers import SCRAPERS
from worker.scrapers import ban as ban_scraper
from worker.scrapers import dvf as dvf_scraper
from worker.scrapers.http import AnnonceBrute
from worker.scrapers import taux as taux_scraper

logger = structlog.get_logger("veille")

DVF_SOURCE = "geo-dvf/latest"


class VeilleInput(BaseModel):
    dry_run: bool = Field(default=False)


class CollecteResult(BaseModel):
    run_id: int | None = None
    nb_vues: int = 0
    nb_nouvelles: int = 0
    nb_filtrees: int = 0
    sources: list[dict] = Field(default_factory=list)
    resume: str = ""
    dry_run: bool = False


def _today() -> date:
    return datetime.now(timezone.utc).date()


@workflows.activity(
    name="veille_collect_source",
    start_to_close_timeout=timedelta(minutes=5),
    retry_policy_max_attempts=2,
)
async def collect_source(source: dict) -> dict:
    """Fetch one source's search page (and its first extra page) and parse its cards."""
    scraper = SCRAPERS.get(source["scraper"])
    if scraper is None:
        return {"annonces": [], "erreur": f"scraper inconnu: {source['scraper']}"}
    from worker.scrapers.http import fetch_all

    urls = [source["url_recherche"]]
    results = await fetch_all(urls)
    first = results[0]
    if isinstance(first, BaseException):
        return {"annonces": [], "erreur": str(first)[:300]}
    annonces = scraper.parse_listing(first)
    return {"annonces": [a.model_dump() for a in annonces], "erreur": None}


@workflows.activity(
    name="veille_enrich_detail",
    start_to_close_timeout=timedelta(minutes=8),
    retry_policy_max_attempts=2,
)
async def enrich_details(source: dict, annonces: list[dict]) -> list[dict]:
    """Fetch each annonce's detail page for the fields the card lacks (terrain, neuf, titre)."""
    import asyncio

    from worker.scrapers.http import fetch_all

    scraper = SCRAPERS.get(source["scraper"])
    if scraper is None or not annonces:
        return annonces
    results = await fetch_all([a["url"] for a in annonces])
    enriched: list[dict] = []
    for annonce, detail in zip(annonces, results, strict=True):
        if isinstance(detail, BaseException):
            enriched.append(annonce)
            continue
        fields = scraper.parse_detail(detail)
        annonce.update(fields)
        enriched.append(annonce)
    return enriched


@workflows.activity(
    name="veille_geocode",
    start_to_close_timeout=timedelta(minutes=8),
    retry_policy_max_attempts=2,
)
async def geocode_annonces(annonces: list[dict]) -> list[dict]:
    """Geocode each annonce on its title and commune, via the official BAN API."""
    import asyncio

    results = await asyncio.gather(
        *(_geocode_one(annonce) for annonce in annonces), return_exceptions=True
    )
    for annonce, result in zip(annonces, results, strict=True):
        if isinstance(result, BaseException):
            continue
        lat, lon, precision = result
        annonce["latitude"] = lat
        annonce["longitude"] = lon
        annonce["precision_geo"] = precision
    return annonces


async def _geocode_one(annonce: dict) -> tuple[float | None, float | None, str | None]:
    query_parts = [part for part in (annonce.get("titre"), annonce.get("commune")) if part]
    if not query_parts:
        return None, None, None
    try:
        point = await ban_scraper.geocode(", ".join(query_parts))
    except Exception:
        return None, None, None
    if point is None and annonce.get("commune"):
        try:
            point = await ban_scraper.geocode(annonce["commune"])
        except Exception:
            return None, None, None
    if point is None:
        return None, None, None
    return point[0], point[1], "adresse"


@workflows.activity(
    name="veille_persist",
    start_to_close_timeout=timedelta(minutes=8),
    retry_policy_max_attempts=1,
)
async def persist_annonces(source: dict, annonces: list[dict], *, dry_run: bool) -> dict:
    """Filter by the criteria, then write the survivors and their price points."""
    today = _today()
    async with get_session_maker()() as session:
        critere = await get_critere(session)
        zones = await list_zones(session)
        vues = 0
        nouvelles = 0
        filtrees = 0
        seen_ids: set[int] = set()
        accepted: list[dict] = []
        for raw in annonces:
            annonce = AnnonceBrute(**raw)
            vues += 1
            verdict = matches_criteria(annonce, critere)
            zone = matches_zones(annonce, zones, annonce_lat=annonce.latitude, annonce_lon=annonce.longitude)
            if not verdict.accepted or zone is None:
                filtrees += 1
                continue
            accepted.append(raw)
            if dry_run:
                continue
            row, is_new = await create_or_update(
                session,
                source_id=source["id"],
                reference_externe=annonce.reference_externe,
                url=annonce.url,
                titre=annonce.titre,
                commune=annonce.commune,
                type_bien=annonce.type_bien,
                prix_eur=annonce.prix_eur,
                surface_m2=annonce.surface_m2,
                terrain_m2=annonce.terrain_m2,
                nb_pieces=annonce.nb_pieces,
                neuf=annonce.neuf,
                today=today,
            )
            seen_ids.add(row.id or 0)
            if is_new:
                nouvelles += 1
            if annonce.prix_eur is not None and row.id is not None:
                await record_price(session, row.id, today, annonce.prix_eur)
        if not dry_run:
            await mark_missing_inactive(session, source["id"], seen_ids, today)
        return {"vues": vues, "nouvelles": nouvelles, "filtrees": filtrees, "acceptees": accepted}


@workflows.activity(
    name="veille_collect_taux",
    start_to_close_timeout=timedelta(minutes=3),
    retry_policy_max_attempts=2,
)
async def collect_taux() -> dict:
    try:
        taux = await taux_scraper.collect_taux(veille_env.taux_immobilier_url)
    except Exception as error:
        return {"ok": False, "erreur": str(error)[:200]}
    if taux is None:
        return {"ok": False, "erreur": "taux introuvables sur la page source"}
    return {"ok": True, "taux": taux.model_dump()}


@workflows.activity(
    name="veille_persist_taux",
    start_to_close_timeout=timedelta(minutes=3),
    retry_policy_max_attempts=1,
)
async def persist_taux(taux: dict, *, dry_run: bool) -> None:
    if dry_run:
        return
    async with get_session_maker()() as session:
        await upsert_taux(session, _taux_row(taux))


def _taux_row(taux: dict):
    from db.models.taux_pret import TauxPret

    return TauxPret(
        date_observation=_today(),
        taux_15_ans=taux.get("taux_15_ans"),
        taux_20_ans=taux.get("taux_20_ans"),
        taux_25_ans=taux.get("taux_25_ans"),
        source=taux.get("source", ""),
    )


@workflows.activity(
    name="veille_collect_dvf",
    start_to_close_timeout=timedelta(minutes=15),
    retry_policy_max_attempts=2,
)
async def collect_dvf() -> dict:
    """Import the latest-year DVF sales of every commune zone that has an INSEE code."""
    year = _today().year
    async with get_session_maker()() as session:
        zones = await list_zones(session)
        communes = sorted({z.code_insee for z in zones if z.code_insee})
    imports = []
    for code_insee in communes:
        try:
            csv_text = await dvf_scraper.fetch_commune_csv(year, code_insee)
        except Exception as error:
            imports.append({"code_insee": code_insee, "ok": False, "erreur": str(error)[:150]})
            continue
        ventes = dvf_scraper.parse_commune_csv(csv_text, code_insee=code_insee, source_dvf=DVF_SOURCE)
        imports.append({"code_insee": code_insee, "ok": True, "ventes": len(ventes), "ventes_data": ventes})
    return {"imports": imports, "annee": year}


@workflows.activity(
    name="veille_persist_dvf",
    start_to_close_timeout=timedelta(minutes=10),
    retry_policy_max_attempts=1,
)
async def persist_dvf(collecte: dict, *, dry_run: bool) -> int:
    """Write the imported sales; returns how many rows were created."""
    if dry_run:
        return 0
    from db.accessors.vente_dvf import upsert as upsert_vente
    from db.models.vente_dvf import VenteDvf

    created = 0
    async with get_session_maker()() as session:
        for import_result in collecte["imports"]:
            for data in import_result.get("ventes_data", []):
                mutation_date = data.get("date_mutation")
                vente = VenteDvf(
                    id_mutation=data["id_mutation"],
                    source_dvf=data["source_dvf"],
                    date_mutation=mutation_date or date(2000, 1, 1),
                    commune=data.get("commune", ""),
                    code_insee=data.get("code_insee", ""),
                    adresse=data.get("adresse", ""),
                    latitude=data.get("latitude"),
                    longitude=data.get("longitude"),
                    type_bien=data.get("type_bien", ""),
                    surface_m2=data.get("surface_m2"),
                    prix_eur=data.get("prix_eur"),
                    prix_m2=data.get("prix_m2"),
                )
                if await upsert_vente(session, vente):
                    created += 1
    return created


@workflows.activity(
    name="veille_send_email",
    start_to_close_timeout=timedelta(minutes=3),
    retry_policy_max_attempts=2,
)
async def send_daily_email(resume: str, nouvelles: list[dict], sources: list[dict], *, dry_run: bool) -> bool:
    if dry_run:
        logger.info("email_skipped", reason="dry_run")
        return False
    lines = [resume, ""]
    if nouvelles:
        lines.append(f"Nouvelles annonces aujourd'hui ({len(nouvelles)}) :")
        for annonce in nouvelles:
            lines.append(
                f"- {annonce.get('titre') or annonce.get('commune')} | "
                f"{annonce.get('prix_eur')} € | {annonce.get('surface_m2')} m² | {annonce.get('url')}"
            )
    else:
        lines.append("Aucune nouvelle annonce aujourd'hui.")
    lines.append("")
    lines.append("Sources : " + "; ".join(f"{s['source']}: {s['etat']}" for s in sources))
    lines.append("Consultez le détail dans SherlockHome.")
    return await send_email(
        subject=f"SherlockHome — veille du {_today().strftime('%d/%m/%Y')}",
        text="\n".join(lines),
    )


@workflows.workflow.define(name="veille_immobiliere")
class VeilleImmobiliere:
    @workflows.workflow.entrypoint
    async def run(self, data: VeilleInput) -> CollecteResult:
        run = await self._start_run(data.dry_run)
        sources_summary: list[dict] = []
        nouvelles: list[dict] = []
        total_vues = 0
        total_nouvelles = 0
        total_filtrees = 0
        try:
            sources = await self._load_sources()
            for source in sources:
                collecte = await collect_source(source)
                if collecte.get("erreur"):
                    await self._record_source_error(source, collecte["erreur"])
                    sources_summary.append({"source": source["nom"], "etat": "erreur", "message": collecte["erreur"]})
                    continue
                enrichies = await enrich_details(source, collecte["annonces"])
                enrichies = await geocode_annonces(enrichies)
                result = await persist_annonces(source, enrichies, dry_run=data.dry_run)
                if not data.dry_run:
                    await self._record_source_ok(source, result["vues"])
                total_vues += result["vues"]
                total_nouvelles += result["nouvelles"]
                total_filtrees += result["filtrees"]
                for annonce in enrichies:
                    if annonce in result["acceptees"]:
                        nouvelles.append(annonce)
                sources_summary.append(
                    {"source": source["nom"], "etat": "ok", "vues": result["vues"], "nouvelles": result["nouvelles"]}
                )
            taux = await collect_taux()
            if taux.get("ok"):
                await persist_taux(taux["taux"], dry_run=data.dry_run)
                sources_summary.append({"source": "taux", "etat": "ok"})
            else:
                sources_summary.append({"source": "taux", "etat": "erreur", "message": taux.get("erreur", "")})
            dvf = await collect_dvf()
            nb_ventes = await persist_dvf(dvf, dry_run=data.dry_run)
            sources_summary.append({"source": "dvf", "etat": "ok", "ventes": nb_ventes})
            resume = (
                f"{total_vues} annonces vues, {total_nouvelles} nouvelles, {total_filtrees} écartées. "
                f"Taux: {'OK' if taux.get('ok') else 'indisponible'}. "
                f"DVF: {nb_ventes} nouvelles ventes."
            )
            await self._finish_run(run, "termine", total_vues, total_nouvelles, total_filtrees, sources_summary, resume,
                                   dry_run=data.dry_run)
            await send_daily_email(resume, nouvelles, sources_summary, dry_run=data.dry_run)
            return CollecteResult(
                run_id=run["id"],
                nb_vues=total_vues,
                nb_nouvelles=total_nouvelles,
                nb_filtrees=total_filtrees,
                sources=sources_summary,
                resume=resume,
                dry_run=data.dry_run,
            )
        except Exception as error:
            logger.error("veille_echec", error=str(error))
            await self._finish_run(run, "echec", total_vues, total_nouvelles, total_filtrees, sources_summary,
                                   f"Échec: {error}", dry_run=data.dry_run)
            raise

    async def _start_run(self, dry_run: bool) -> dict:
        if dry_run:
            return {"id": None}
        async with get_session_maker()() as session:
            run = await create_run(session, dry_run=dry_run)
            return {"id": run.id}

    async def _load_sources(self) -> list[dict]:
        async with get_session_maker()() as session:
            sources = await list_sources(session)
            return [
                {"id": s.id, "nom": s.nom, "scraper": s.scraper, "url_recherche": s.url_recherche}
                for s in sources
            ]

    async def _record_source_ok(self, source: dict, nb_vues: int) -> None:
        async with get_session_maker()() as session:
            from db.accessors.source import get_source

            row = await get_source(session, source["id"])
            if row is not None:
                await record_collect_state(session, row, etat="ok", message=f"{nb_vues} annonces vues")

    async def _record_source_error(self, source: dict, message: str) -> None:
        async with get_session_maker()() as session:
            from db.accessors.source import get_source

            row = await get_source(session, source["id"])
            if row is not None:
                await record_collect_state(session, row, etat="erreur", message=message)

    async def _finish_run(
        self,
        run: dict,
        statut: str,
        vues: int,
        nouvelles: int,
        filtrees: int,
        sources: list[dict],
        resume: str,
        *,
        dry_run: bool,
    ) -> None:
        if dry_run or run["id"] is None:
            return
        async with get_session_maker()() as session:
            from db.accessors.collecte_run import get_last_run

            row = await get_last_run(session)
            if row is not None and row.id == run["id"]:
                await finish_run(
                    session,
                    row,
                    statut=statut,
                    nb_annonces_vues=vues,
                    nb_annonces_nouvelles=nouvelles,
                    nb_annonces_filtrees=filtrees,
                    details_sources=json.dumps(sources, ensure_ascii=False),
                    resume=resume,
                )
