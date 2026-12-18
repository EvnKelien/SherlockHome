"""Database integration for the daily workflow: upserts, history, indicators, synthesis."""

import json
import statistics
from datetime import UTC, date, datetime, timedelta

from sqlmodel import select

from db.engine import get_session_maker
from db.models.annonce import Annonce
from db.models.critere import Critere
from db.models.historique_prix import HistoriquePrix
from db.models.indicateur_marche import IndicateurMarche
from db.models.synthese_journaliere import SyntheseJournaliere
from db.models.vente_dvf import VenteDvf
from db.models.zone import Zone
from worker.veille.domain import (
    AnnonceBrute,
    DonneesSynthese,
    ResultatCollecte,
    ResumeDvf,
    ResumeIntegration,
    StatsZone,
    VenteBrute,
)
from worker.veille.fingerprint import fingerprint_annonce
from worker.veille.zone_geo import ZoneGeo


def _aujourdhui() -> date:
    return datetime.now(UTC).date()


async def list_zones() -> list[ZoneGeo]:
    async with get_session_maker()() as session:
        rows = (await session.execute(select(Zone).where(Zone.active == True))).scalars().all()  # noqa: E712
        return [
            ZoneGeo(
                id=zone.id or 0,
                nom=zone.nom,
                type_zone=zone.type_zone,
                code_insee=zone.code_insee,
                adresse=zone.adresse,
                lat=zone.lat,
                lon=zone.lon,
                rayon_km=zone.rayon_km,
            )
            for zone in rows
        ]


async def lire_criteres() -> dict[str, str]:
    async with get_session_maker()() as session:
        rows = (await session.execute(select(Critere))).scalars().all()
        return {critere.cle: critere.valeur for critere in rows}


async def geocoder_annonces(annonces: list[AnnonceBrute]) -> list[AnnonceBrute]:
    """Fill missing coordinates through the BAN; announcements already located pass through."""
    from worker.veille.geocoding import geocode

    for annonce in annonces:
        if annonce.lat is not None and annonce.code_insee:
            continue
        adresse = ", ".join(part for part in (annonce.rue, annonce.ville) if part)
        if not adresse:
            continue
        resultat = await geocode(adresse)
        if resultat:
            annonce.lat = resultat["lat"]
            annonce.lon = resultat["lon"]
            annonce.code_insee = annonce.code_insee or resultat["code_insee"]
            annonce.ville = annonce.ville or resultat["ville"]
    return annonces


async def enregistrer_etats_sources(lignes: list[dict[str, Any]]) -> None:
    """One row per source per run: the dashboard's who-answered-and-who-failed table."""
    from datetime import UTC as _UTC, datetime as _datetime

    from db.models.etat_source import EtatSource

    maintenant = _datetime.now(_UTC)
    async with get_session_maker()() as session:
        for ligne in lignes:
            session.add(
                EtatSource(
                    date_collecte=maintenant.date(),
                    source=str(ligne["source"]),
                    nb_annonces=int(ligne.get("nb_annonces") or 0),
                    erreur=ligne.get("erreur"),
                )
            )
        await session.commit()


async def integrer_annonces(collectes: list[ResultatCollecte]) -> ResumeIntegration:
    resume = ResumeIntegration(sources_total=len(collectes))
    maintenant = datetime.now(UTC)

    async with get_session_maker()() as session:
        for collecte in collectes:
            resume.par_source[collecte.source] = len(collecte.annonces)
            if collecte.erreur:
                resume.erreurs[collecte.source] = collecte.erreur
            else:
                resume.sources_ok += 1
            for brute in collecte.annonces:
                fp = fingerprint_annonce(
                    rue=brute.rue,
                    code_insee=brute.code_insee,
                    ville=brute.ville,
                    surface_m2=brute.surface_m2,
                    nb_pieces=brute.nb_pieces,
                )
                existante = (
                    await session.execute(
                        select(Annonce).where(Annonce.source == brute.source, Annonce.id_source == brute.id_source)
                    )
                ).scalars().first()
                if existante is None:
                    session.add(
                        Annonce(
                            fingerprint=fp,
                            source=brute.source,
                            id_source=brute.id_source,
                            titre=brute.titre,
                            type_bien=brute.type_bien,
                            surface_m2=brute.surface_m2,
                            terrain_m2=brute.terrain_m2,
                            nb_pieces=brute.nb_pieces,
                            dpe=brute.dpe,
                            prix_eur=brute.prix_eur,
                            prix_m2=round(brute.prix_eur / brute.surface_m2) if brute.surface_m2 else None,
                            rue=brute.rue,
                            code_insee=brute.code_insee,
                            ville=brute.ville,
                            lat=brute.lat,
                            lon=brute.lon,
                            url=brute.url,
                        )
                    )
                    session.add(HistoriquePrix(source=brute.source, fingerprint=fp, prix_eur=brute.prix_eur))
                    resume.nouveautes += 1
                else:
                    if abs(existante.prix_eur - brute.prix_eur) > 0.5:
                        variation = brute.prix_eur - existante.prix_eur
                        session.add(
                            HistoriquePrix(
                                source=brute.source,
                                fingerprint=fp,
                                prix_eur=brute.prix_eur,
                                variation_eur=variation,
                                variation_pct=round(100 * variation / existante.prix_eur, 2),
                            )
                        )
                        if variation < 0:
                            resume.baisses_prix += 1
                        else:
                            resume.hausses_prix += 1
                        existante.prix_eur = brute.prix_eur
                        existante.prix_m2 = (
                            round(brute.prix_eur / brute.surface_m2) if brute.surface_m2 else None
                        )
                    existante.derniere_observation = maintenant
                    existante.statut = "active"

        await session.commit()

    resume.sorties = await _retirer_annonces_anciennes()
    return resume


async def _retirer_annonces_anciennes() -> int:
    """Mark announcements unseen for over 48 h as withdrawn (a silent source keeps its rows)."""
    limite = datetime.now(UTC) - timedelta(hours=48)
    async with get_session_maker()() as session:
        actives = (await session.execute(select(Annonce).where(Annonce.statut == "active"))).scalars().all()
        sorties = 0
        for annonce in actives:
            if annonce.derniere_observation < limite:
                annonce.statut = "retiree"
                sorties += 1
        await session.commit()
        return sorties


async def integrer_dvf(ventes: list[VenteBrute]) -> ResumeDvf:
    async with get_session_maker()() as session:
        connues = {
            id_mutation
            for id_mutation in (
                await session.execute(select(VenteDvf.id_mutation).where(VenteDvf.id_mutation != None))  # noqa: E711
            )
            .scalars()
            .all()
            if id_mutation is not None
        }
        ajoutees = 0
        for vente in ventes:
            cle = vente.id_mutation or f"{vente.rue}-{vente.date_mutation}-{vente.prix_eur}"
            if cle in connues:
                continue
            session.add(
                VenteDvf(
                    id_mutation=vente.id_mutation,
                    date_mutation=date.fromisoformat(vente.date_mutation),
                    type_bien=vente.type_bien,
                    surface_batie_m2=vente.surface_batie_m2,
                    surface_terrain_m2=vente.surface_terrain_m2,
                    nb_pieces=vente.nb_pieces,
                    prix_eur=vente.prix_eur,
                    prix_m2=round(vente.prix_eur / vente.surface_batie_m2) if vente.surface_batie_m2 else None,
                    rue=vente.rue,
                    code_insee=vente.code_insee,
                    ville=vente.ville,
                    lat=vente.lat,
                    lon=vente.lon,
                )
            )
            connues.add(cle)
            ajoutees += 1
        await session.commit()
        total = len((await session.execute(select(VenteDvf.id))).scalars().all())
        return ResumeDvf(ventes_ajoutees=ajoutees, ventes_totales=total)


def _dans_zone(*, zone: ZoneGeo, code_insee: str | None, lat: float | None, lon: float | None) -> bool:
    if zone.type_zone == "commune":
        return bool(code_insee) and code_insee == zone.code_insee
    if zone.lat is None or zone.lon is None or zone.rayon_km is None:
        return False
    if lat is None or lon is None:
        return False
    from math import asin, cos, radians, sin, sqrt

    phi1, phi2 = radians(zone.lat), radians(lat)
    dphi, dlambda = radians(lat - zone.lat), radians(lon - zone.lon)
    a = sin(dphi / 2) ** 2 + cos(phi1) * cos(phi2) * sin(dlambda / 2) ** 2
    return 2 * 6371.0 * asin(sqrt(a)) <= zone.rayon_km


async def calculer_stats_zones(zones: list[ZoneGeo], resume: ResumeIntegration) -> list[StatsZone]:
    maintenant = datetime.now(UTC)
    il_y_a_7j = maintenant - timedelta(days=7)
    il_y_a_12mois = _aujourdhui() - timedelta(days=365)

    async with get_session_maker()() as session:
        annonces = (await session.execute(select(Annonce))).scalars().all()
        ventes = (
            await session.execute(select(VenteDvf).where(VenteDvf.date_mutation >= il_y_a_12mois))
        ).scalars().all()
        baisses = (
            await session.execute(
                select(HistoriquePrix).where(
                    HistoriquePrix.variation_eur != None,  # noqa: E711
                    HistoriquePrix.date_observation >= il_y_a_7j,
                )
            )
        ).scalars().all()
        indicateurs_passe = (await session.execute(select(IndicateurMarche))).scalars().all()

    stats: list[StatsZone] = []
    for zone in zones:
        annonces_zone = [
            a for a in annonces if _dans_zone(zone=zone, code_insee=a.code_insee, lat=a.lat, lon=a.lon)
        ]
        actives = [a for a in annonces_zone if a.statut == "active"]
        prix_m2 = [a.prix_m2 for a in actives if a.prix_m2]
        ventes_zone = [
            v for v in ventes if _dans_zone(zone=zone, code_insee=v.code_insee, lat=v.lat, lon=v.lon)
        ]
        prix_m2_dvf = [v.prix_m2 for v in ventes_zone if v.prix_m2]
        fingerprints_zone = {a.fingerprint for a in annonces_zone}
        baisses_zone = sum(1 for b in baisses if b.fingerprint in fingerprints_zone)

        precedents = [
            ind
            for ind in indicateurs_passe
            if ind.zone_id == zone.id and ind.date_snapshot <= _aujourdhui() - timedelta(days=25)
        ]
        variation_pct = None
        if precedents and prix_m2:
            precedent = max(precedents, key=lambda ind: ind.date_snapshot)
            if precedent.prix_m2_median_annonces:
                variation_pct = round(
                    100 * (statistics.median(prix_m2) / precedent.prix_m2_median_annonces - 1), 2
                )

        stats.append(
            StatsZone(
                zone_id=zone.id,
                zone_nom=zone.nom,
                nb_offres_actives=len(actives),
                nb_nouveautes=resume.nouveautes,
                nb_baisses_prix_7j=baisses_zone,
                nb_sorties_7j=sum(
                    1
                    for a in annonces_zone
                    if a.statut == "retiree" and a.derniere_observation >= il_y_a_7j
                ),
                prix_m2_median_annonces=statistics.median(prix_m2) if prix_m2 else None,
                prix_m2_median_dvf=statistics.median(prix_m2_dvf) if prix_m2_dvf else None,
                nb_ventes_dvf_12m=len(ventes_zone),
                variation_prix_m2_vs_30j_pct=variation_pct,
            )
        )
    return stats


async def enregistrer_indicateurs(stats: list[StatsZone], taux: dict) -> None:
    aujourdhui = _aujourdhui()
    async with get_session_maker()() as session:
        for stat in stats:
            existante = (
                await session.execute(
                    select(IndicateurMarche).where(
                        IndicateurMarche.zone_id == stat.zone_id,
                        IndicateurMarche.date_snapshot == aujourdhui,
                    )
                )
            ).scalars().first()
            if existante is not None:
                existante.nb_offres_actives = stat.nb_offres_actives
                existante.nb_nouveautes = stat.nb_nouveautes
                existante.nb_baisses_prix_7j = stat.nb_baisses_prix_7j
                existante.nb_sorties_7j = stat.nb_sorties_7j
                existante.prix_m2_median_annonces = stat.prix_m2_median_annonces
                existante.prix_m2_median_dvf = stat.prix_m2_median_dvf
                existante.nb_ventes_dvf_12m = stat.nb_ventes_dvf_12m
                existante.taux_15_ans = taux.get("taux_15_ans")
                existante.taux_20_ans = taux.get("taux_20_ans")
                existante.taux_25_ans = taux.get("taux_25_ans")
            else:
                session.add(
                    IndicateurMarche(
                        zone_id=stat.zone_id,
                        date_snapshot=aujourdhui,
                        nb_offres_actives=stat.nb_offres_actives,
                        nb_nouveautes=stat.nb_nouveautes,
                        nb_baisses_prix_7j=stat.nb_baisses_prix_7j,
                        nb_sorties_7j=stat.nb_sorties_7j,
                        prix_m2_median_annonces=stat.prix_m2_median_annonces,
                        prix_m2_median_dvf=stat.prix_m2_median_dvf,
                        nb_ventes_dvf_12m=stat.nb_ventes_dvf_12m,
                        taux_15_ans=taux.get("taux_15_ans"),
                        taux_20_ans=taux.get("taux_20_ans"),
                        taux_25_ans=taux.get("taux_25_ans"),
                    )
                )
        await session.commit()


async def enregistrer_synthese(
    donnees: DonneesSynthese, resume_md: str, faits: list[str], sources_ok: int, sources_total: int
) -> None:
    aujourdhui = _aujourdhui()
    async with get_session_maker()() as session:
        existante = (
            await session.execute(
                select(SyntheseJournaliere).where(SyntheseJournaliere.date_synthese == aujourdhui)
            )
        ).scalars().first()
        contenu = SyntheseJournaliere(
            date_synthese=aujourdhui,
            resume_md=resume_md,
            donnees_json=json.dumps(
                {"donnees": donnees.model_dump(), "faits_marquants": faits}, ensure_ascii=False
            ),
            nb_nouveautes=sum(zone.nb_nouveautes for zone in donnees.zones),
            nb_baisses_prix=sum(zone.nb_baisses_prix_7j for zone in donnees.zones),
            sources_ok=sources_ok,
            sources_total=sources_total,
            created_at=datetime.now(UTC),
        )
        if existante is not None:
            existante.resume_md = contenu.resume_md
            existante.donnees_json = contenu.donnees_json
            existante.nb_nouveautes = contenu.nb_nouveautes
            existante.nb_baisses_prix = contenu.nb_baisses_prix
            existante.sources_ok = contenu.sources_ok
            existante.sources_total = contenu.sources_total
            existante.created_at = contenu.created_at
        else:
            session.add(contenu)
        await session.commit()
