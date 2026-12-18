"""The daily veille immobiliere workflow: collect, integrate, measure, synthesize."""

from datetime import timedelta

import mistralai.workflows as workflows
from pydantic import BaseModel

from worker.veille.domain import (
    DonneesSynthese,
    ResultatCollecte,
    ResultatDvf,
    ResultatTaux,
    ResumeDvf,
    ResumeIntegration,
    StatsZone,
    SyntheseDuJour,
)
from worker.veille.zone_geo import ZoneGeo


class VeilleInput(BaseModel):
    dry_run: bool = False


class VeilleResume(BaseModel):
    date: str
    annonces_collectees: int = 0
    nouveautes: int = 0
    baisses_prix: int = 0
    sorties: int = 0
    ventes_dvf_ajoutees: int = 0
    erreur_dvf: str | None = None
    sources_ok: int = 0
    sources_total: int = 0
    erreurs_sources: dict[str, str] = {}
    synthese: str | None = None
    dry_run: bool = False


@workflows.activity(
    name="veille-date_du_jour",
    start_to_close_timeout=timedelta(seconds=10),
)
async def date_du_jour() -> str:
    from datetime import UTC, datetime

    return datetime.now(UTC).date().isoformat()


@workflows.activity(
    name="veille-lire_criteres",
    start_to_close_timeout=timedelta(seconds=30),
)
async def lire_criteres_activite() -> dict[str, str]:
    from worker.veille.store import lire_criteres

    return await lire_criteres()


@workflows.activity(
    name="veille-charger_zones",
    start_to_close_timeout=timedelta(seconds=30),
)
async def charger_zones() -> list[ZoneGeo]:
    from worker.veille.store import list_zones

    return await list_zones()


@workflows.activity(
    name="veille-resoudre_zones",
    start_to_close_timeout=timedelta(minutes=2),
)
async def resoudre_zones(zones: list[ZoneGeo]) -> list[ZoneGeo]:
    """Geocode rayon-zone centers once per run; the config route persists them."""
    from worker.veille.geocoding import geocode_zone

    for zone in zones:
        if zone.type_zone == "rayon" and zone.lat is None:
            resultat = await geocode_zone(zone.adresse, zone.nom)
            if resultat:
                zone.lat = resultat["lat"]
                zone.lon = resultat["lon"]
                zone.code_insee = zone.code_insee or resultat["code_insee"]
    return zones


@workflows.activity(
    name="veille-collecter_annonces",
    start_to_close_timeout=timedelta(minutes=10),
    retry_policy_max_attempts=2,
)
async def collecter_annonces(zones: list[ZoneGeo]) -> list[ResultatCollecte]:
    from worker.veille.sources import collecter_annonces as collecter

    criteres = await lire_criteres_activite()
    resultats = await collecter(zones, criteres)
    return list(resultats.values())


@workflows.activity(
    name="veille-geocoder_annonces",
    start_to_close_timeout=timedelta(minutes=15),
    retry_policy_max_attempts=2,
)
async def geocoder_annonces(collectes: list[ResultatCollecte]) -> list[ResultatCollecte]:
    from worker.veille.store import geocoder_annonces as geocoder

    annonces = [annonce for collecte in collectes for annonce in collecte.annonces]
    await geocoder(annonces)
    return collectes


@workflows.activity(
    name="veille-integrer_annonces",
    start_to_close_timeout=timedelta(minutes=5),
    retry_policy_max_attempts=1,
)
async def integrer_annonces(collectes: list[ResultatCollecte]) -> ResumeIntegration:
    from worker.veille.store import integrer_annonces as integrer

    return await integrer(collectes)


@workflows.activity(
    name="veille-collecter_dvf",
    start_to_close_timeout=timedelta(minutes=20),
    retry_policy_max_attempts=2,
)
async def collecter_dvf(zones: list[ZoneGeo]) -> ResultatDvf:
    from worker.veille.sources.dvf import collecter_dvf as collecter

    return await collecter(zones)


@workflows.activity(
    name="veille-integrer_dvf",
    start_to_close_timeout=timedelta(minutes=5),
    retry_policy_max_attempts=1,
)
async def integrer_dvf(ventes_dvf: ResultatDvf) -> ResumeDvf:
    from worker.veille.store import integrer_dvf as integrer

    return await integrer(ventes_dvf.ventes)


@workflows.activity(
    name="veille-enregistrer_etats_sources",
    start_to_close_timeout=timedelta(minutes=5),
    retry_policy_max_attempts=1,
)
async def enregistrer_etats(lignes: list[dict[str, str | int | None]]) -> None:
    from worker.veille.store import enregistrer_etats_sources

    await enregistrer_etats_sources(lignes)


@workflows.activity(
    name="veille-calculer_stats",
    start_to_close_timeout=timedelta(minutes=5),
)
async def calculer_stats(zones: list[ZoneGeo], resume: ResumeIntegration) -> list[StatsZone]:
    from worker.veille.store import calculer_stats_zones

    return await calculer_stats_zones(zones, resume)


@workflows.activity(
    name="veille-collecter_taux",
    start_to_close_timeout=timedelta(seconds=30),
)
async def collecter_taux() -> ResultatTaux:
    from worker.veille.sources.taux import collecter_taux as collecter

    return await collecter()


@workflows.activity(
    name="veille-enregistrer_indicateurs",
    start_to_close_timeout=timedelta(minutes=5),
    retry_policy_max_attempts=1,
)
async def enregistrer_indicateurs(stats: list[StatsZone], taux: ResultatTaux) -> None:
    from worker.veille.store import enregistrer_indicateurs as enregistrer

    await enregistrer(stats, taux.model_dump())


@workflows.activity(
    name="veille-enregistrer_synthese",
    start_to_close_timeout=timedelta(minutes=5),
    retry_policy_max_attempts=1,
)
async def enregistrer_synthese(
    donnees: DonneesSynthese, synthese: SyntheseDuJour, sources_ok: int, sources_total: int
) -> None:
    from worker.veille.store import enregistrer_synthese as enregistrer

    await enregistrer(
        donnees, synthese.resume_markdown, synthese.faits_marquants, sources_ok, sources_total
    )


def _invite_synthese(donnees: DonneesSynthese) -> str:
    import json

    criteres = (
        "\n".join(f"- {cle}: {valeur}" for cle, valeur in sorted(donnees.criteres.items()))
        or "aucun critère renseigné"
    )
    return (
        "Tu rédiges la synthèse quotidienne d'une veille immobilière personnelle "
        "(maisons à vendre, France). Rédige EN FRANÇAIS, à partir UNIQUEMENT des chiffres "
        "fournis ci-dessous, sans jamais inventer de chiffre ni de fait.\n\n"
        "DONNÉES DU JOUR:\n"
        f"{json.dumps(donnees.model_dump(), ensure_ascii=False, indent=1)}\n\n"
        f"CRITÈRES DE L'ACHETEUR:\n{criteres}\n\n"
        "Format attendu: un court paragraphe d'ouverture (2-3 phrases sur la situation du jour), "
        "puis une ligne par zone sous forme de puce '- <zone>: <faits chiffrés>'. "
        "Si les erreurs de sources sont non vides, signale en une phrase quelles sources sont "
        "silencieuses. Ne commente que ce que les données montrent."
    )


@workflows.workflow.define(name="veille_immobiliere")
class VeilleImmobiliere:
    @workflows.workflow.entrypoint
    async def run(self, data: VeilleInput) -> VeilleResume:
        from mistralai.workflows.plugins.mistralai import (
            ChatCompletionRequest,
            UserMessage,
            chat_parse_to_model,
        )

        aujourdhui = await date_du_jour()
        zones = await resoudre_zones(await charger_zones())
        import structlog

        structlog.get_logger("veille").info(
            "zones_resolues",
            zones=[
                {
                    "nom": zone.nom,
                    "type": zone.type_zone,
                    "insee": zone.code_insee,
                    "lat": zone.lat,
                    "lon": zone.lon,
                    "rayon_km": zone.rayon_km,
                }
                for zone in zones
            ],
        )
        collectes = await geocoder_annonces(await collecter_annonces(zones))
        nb_annonces = sum(len(collecte.annonces) for collecte in collectes)
        erreurs = {collecte.source: collecte.erreur for collecte in collectes if collecte.erreur}

        if data.dry_run:
            return VeilleResume(
                date=aujourdhui,
                annonces_collectees=nb_annonces,
                sources_ok=sum(1 for collecte in collectes if not collecte.erreur),
                sources_total=len(collectes),
                erreurs_sources=erreurs,
                dry_run=True,
            )

        resume = await integrer_annonces(collectes)
        ventes_dvf = await collecter_dvf(zones)
        resume_dvf = await integrer_dvf(ventes_dvf)
        await enregistrer_etats(
            [
                {"source": collecte.source, "nb_annonces": len(collecte.annonces), "erreur": collecte.erreur}
                for collecte in collectes
            ]
            + [{"source": "dvf", "nb_annonces": len(ventes_dvf.ventes), "erreur": ventes_dvf.erreur}]
        )
        stats = await calculer_stats(zones, resume)
        taux = await collecter_taux()
        await enregistrer_indicateurs(stats, taux)

        donnees = DonneesSynthese(
            date=aujourdhui,
            zones=stats,
            taux_15_ans=taux.taux_15_ans,
            taux_20_ans=taux.taux_20_ans,
            taux_25_ans=taux.taux_25_ans,
            taux_note=taux.note,
            criteres=await lire_criteres_activite(),
            erreurs_sources=erreurs,
        )
        request = ChatCompletionRequest(
            model="mistral-small-latest",
            messages=[UserMessage(content=_invite_synthese(donnees))],
        )
        synthese = await chat_parse_to_model(SyntheseDuJour, request)
        await enregistrer_synthese(donnees, synthese, resume.sources_ok, resume.sources_total)

        return VeilleResume(
            date=aujourdhui,
            annonces_collectees=nb_annonces,
            nouveautes=resume.nouveautes,
            baisses_prix=resume.baisses_prix,
            sorties=resume.sorties,
            ventes_dvf_ajoutees=resume_dvf.ventes_ajoutees,
            erreur_dvf=resume_dvf.erreur,
            sources_ok=resume.sources_ok,
            sources_total=resume.sources_total,
            erreurs_sources=erreurs,
            synthese=synthese.resume_markdown,
        )
