"""Local Angers agencies: their engines render listings server-side, so plain HTML is enough.

Three engines cover the agencies found in Angers — GLI/office2 (La Réussite, Côté
Immobilier, Laurendeau), La Boîte Immo (La Maison Angevine) and Etoile Immobilière's
own stack. Antoine Immobilier (JS-only), Delanjou (no listing links) and Nestenn
(broken) stay out. Only existing houses are kept: new-build sections (`neuf`,
`programme`, `vefa`) are rejected, and a listing is kept only when its city
(BAN-geocoded, one call per distinct city per run) falls inside a watched zone.
"""

import re
from dataclasses import dataclass
from typing import Any
from urllib.parse import urljoin

from worker.veille.domain import AnnonceBrute, ResultatCollecte
from worker.veille.http import get_text_lenient
from worker.veille.sources._commun import collecte_protégée
from worker.veille.zone_geo import ZoneGeo

NEUF = re.compile(r"(?:^|/|-)(?:neuf|programme|vefa)(?:/|-|\.|$)", re.IGNORECASE)
VILLE_CP = re.compile(r"([A-ZÀ-Þ][\w'\- ]+?)\s*\(\d{5}\)")


@dataclass(frozen=True)
class Agence:
    nom: str
    moteur: str
    url: str


AGENCES = (
    Agence("la-reussite-immo", "gli", "https://www.lareussiteimmo.com/annonces/transaction/Vente-Maison.html"),
    Agence("cote-immobilier", "gli", "https://www.coteimmobilier.fr/annonces/transaction/Vente-Maison.html"),
    Agence("laurendeau-immobilier", "gli", "https://www.laurendeauimmobilier.fr/annonces/transaction/Vente-Maison.html"),
    Agence("la-maison-angevine", "boite-immo", "https://www.lamaisonangevine.com/vente/maisons-villas/1"),
    Agence("etoile-immobiliere", "etoile", "https://www.etoile-immobiliere.fr/vente/1"),
)


def _texte(fragment: str) -> str:
    """Readable text out of an HTML fragment: entities (incl. narrow nbsp) and tags out."""
    import html as html_module

    fragment = fragment.replace("&#8239;", " ").replace("&nbsp;", " ")
    fragment = html_module.unescape(fragment)
    fragment = re.sub(r"<[^>]+>", " ", fragment)
    return re.sub(r"\s+", " ", fragment).strip()


def _nombre(texte: str | None) -> float | None:
    if not texte:
        return None
    brut = texte.strip().replace("\u00a0", "").replace(" ", "").replace(",", ".")
    try:
        return float(brut)
    except ValueError:
        return None


def _ville(texte: str) -> str | None:
    """The city sits after the last 'Voir le bien' marker, away from the badge words."""
    segment = re.split(r"voir le bien", texte, flags=re.IGNORECASE)[-1]
    match = VILLE_CP.search(segment) or VILLE_CP.search(texte)
    if not match:
        return None
    return match.group(1).strip()


def _fenetres(html: str, motif: re.Pattern[str]) -> list[tuple[re.Match[str], str]]:
    """Slice the page into per-listing windows: one match to the next distinct match."""
    matches = list(motif.finditer(html))
    fenetres: list[tuple[re.Match[str], str]] = []
    vues: set[str] = set()
    for index, match in enumerate(matches):
        if match.group(1) in vues:
            continue
        vues.add(match.group(1))
        fin = matches[index + 1].start() if index + 1 < len(matches) else match.end() + 6000
        fenetres.append((match, html[match.end() : fin]))
    return fenetres


def _blocs_avant(html: str, motif: re.Pattern[str]) -> dict[str, str]:
    """Map each listing id to the HTML chunk rendered just before its link.

    La Boîte Immo puts the city/pieces/surface strip ahead of the card's link, so
    the strip belongs to the card it introduces, not to the previous one.
    """
    matches = list(motif.finditer(html))
    blocs: dict[str, str] = {}
    for index, match in enumerate(matches):
        if match.group(2) in blocs:
            continue
        debut = matches[index - 1].end() if index > 0 else max(0, match.start() - 1200)
        blocs[match.group(2)] = html[debut : match.start()]
    return blocs


def _annonces_gli(html: str, base_url: str) -> list[AnnonceBrute]:
    motif = re.compile(r'<a href="\.\./fiches/([^"]+)/([^"]+)\.html"')
    annonces: list[AnnonceBrute] = []
    for match, fenetre in _fenetres(html, motif):
        if NEUF.search(match.group(2)) or NEUF.search(fenetre[:400]):
            continue
        data_prix = re.search(r'data-price="(\d+)"', fenetre)
        prix = float(data_prix.group(1)) if data_prix else None
        if not prix:
            continue
        texte = _texte(fenetre)
        nom = re.search(r'class="product-name ellipsis">\s*<span>(.*?)</span>', fenetre, re.DOTALL)
        ville = re.search(r'class="product-name ellipsis".*?<span>,\s*</span>\s*<span>(.*?)</span>', fenetre, re.DOTALL)
        pieces = re.search(r'data-list__item--NbPiece.*?--value">\s*(\d+)', fenetre, re.DOTALL)
        surface = re.search(r'data-list__item--Surface.*?--value">\s*([\d,.\s]+)', fenetre, re.DOTALL)
        annonces.append(
            AnnonceBrute(
                source="agence",
                id_source=f"gli-{match.group(1)}",
                titre=_texte(nom.group(1)) or match.group(2).replace("-", " "),
                type_bien="maison",
                surface_m2=_nombre(surface.group(1)) if surface else None,
                nb_pieces=int(pieces.group(1)) if pieces else None,
                prix_eur=prix,
                ville=_texte(ville.group(1)) if ville else None,
                url=urljoin(base_url, f"fiches/{match.group(1)}/{match.group(2)}.html"),
            )
        )
    return annonces


def _annonces_boite_immo(html: str, base_url: str) -> list[AnnonceBrute]:
    motif = re.compile(r'href="(/vente/[\w-]+/[\w-]+/1-maison/[\w-]+/(\d+)-[\w-]+/)"')
    annonces: list[AnnonceBrute] = []
    avant = _blocs_avant(html, motif)
    for match, fenetre in _fenetres(html, motif):
        if NEUF.search(match.group(1)):
            continue
        texte = _texte(fenetre)
        prix_match = re.search(r"(\d[\d\s]{2,12})\s*€", texte)
        prix = _nombre(prix_match.group(1)) if prix_match else None
        if not prix:
            continue
        affiche = _texte(avant.get(match.group(2), ""))
        pieces = re.search(r"(\d+)\s*pi[èe]ces?", affiche)
        surface = re.search(r"(\d+(?:[.,]\d+)?)\s*m[²2]?", affiche[pieces.end() :]) if pieces else None
        titre_match = re.search(r'link-bloc">\s*(.*?)\s*</a>', fenetre, re.DOTALL)
        annonces.append(
            AnnonceBrute(
                source="agence",
                id_source=f"mav-{match.group(2)}",
                titre=_texte(titre_match.group(1)) or None,
                type_bien="maison",
                surface_m2=_nombre(surface.group(1)) if surface else None,
                nb_pieces=int(pieces.group(1)) if pieces else None,
                prix_eur=prix,
                ville=_ville(affiche),
                url=urljoin(base_url, match.group(1)),
            )
        )
    return annonces


def _annonces_etoile(html: str, base_url: str) -> list[AnnonceBrute]:
    motif = re.compile(r'href="(/vente/\d+-[\w-]+/maison/[\w-]+/(\d+)-[\w-]+/)"')
    annonces: list[AnnonceBrute] = []
    for match, fenetre in _fenetres(html, motif):
        if NEUF.search(match.group(1)):
            continue
        texte = _texte(fenetre)
        prix_match = re.search(r"(\d[\d\s]{2,12})\s*€", texte)
        prix = _nombre(prix_match.group(1)) if prix_match else None
        if not prix:
            continue
        surface = (
            re.search(r"(\d+(?:[.,]\d+)?)\s*m[²2]?\s*(?:-|–)\s*$", texte[: prix_match.start()]) or re.search(r"(\d+(?:[.,]\d+)?)\s*m[²2]?", texte[prix_match.start() :][:40])
        ) if prix_match else None
        pieces = re.search(r"/t(\d+)/", match.group(1))
        annonces.append(
            AnnonceBrute(
                source="agence",
                id_source=f"etoile-{match.group(2)}",
                titre=match.group(1).rstrip("/").rsplit("/", 1)[-1].split("-", 1)[-1].replace("-", " "),
                type_bien="maison",
                surface_m2=_nombre(surface.group(1)) if surface else None,
                nb_pieces=int(pieces.group(1)) if pieces else None,
                prix_eur=prix,
                ville=_ville(texte),
                url=urljoin(base_url, match.group(1)),
            )
        )
    return annonces


MOTEURS = {
    "gli": _annonces_gli,
    "boite-immo": _annonces_boite_immo,
    "etoile": _annonces_etoile,
}

PAGE_SUIVANTE = {
    "gli": lambda url, page: re.sub(r"Vente-Maison(?:-\d+)?\.html$", f"Vente-Maison-{page}.html", url),
    "boite-immo": lambda url, page: re.sub(r"/maisons-villas/\d+/?$", f"/maisons-villas/{page}/", url),
    "etoile": lambda url, page: re.sub(r"/vente/\d+/?$", f"/vente/{page}/", url),
}


async def _villes_geo(annonces: list[AnnonceBrute]) -> dict[str, dict[str, Any]]:
    """Geocode each distinct city once through the BAN, cached for the run.

    Agency cards carry bare city names, which the BAN sometimes resolves to a
    namesake elsewhere: the department is appended first, then retried bare.
    """
    from worker.veille.geocoding import geocode

    villes: dict[str, dict[str, Any]] = {}
    import structlog

    logger = structlog.get_logger("veille.sources")
    for annonce in annonces:
        cle = (annonce.ville or "").strip().lower()
        if not cle or cle in villes:
            continue
        try:
            villes[cle] = await geocode(f"{annonce.ville}, Maine-et-Loire") or await geocode(annonce.ville or "") or {}
        except Exception as exc:  # noqa: BLE001 - one bad city must not fail the source
            logger.warning("agence_ville_non_geocodee", ville=annonce.ville, erreur=str(exc)[:200])
            villes[cle] = {}
    ratees = [ville for ville, geo in villes.items() if not geo]
    if ratees:
        logger.warning("agences_villes_sans_coordonnees", villes=ratees[:20])
    return villes


def _localiser(annonce: AnnonceBrute, zones: list[ZoneGeo], geos: dict[str, dict[str, Any]]) -> bool:
    """Keep the listing when its city matches a zone: by INSEE code, or centroid inside a circle.

    Agency cards expose no address, so the circle test uses the city centroid —
    cities whose center sits outside the radius stay out even when some of their
    streets would be in.
    """
    from math import asin, cos, radians, sin, sqrt

    geo = geos.get((annonce.ville or "").strip().lower()) or {}
    lat, lon = geo.get("lat"), geo.get("lon")
    for zone in zones:
        if geo.get("code_insee") and geo["code_insee"] == zone.code_insee:
            _remplir(annonce, geo)
            return True
        if (
            zone.type_zone == "rayon"
            and zone.lat is not None
            and zone.lon is not None
            and zone.rayon_km is not None
            and lat is not None
            and lon is not None
        ):
            phi1, phi2 = radians(zone.lat), radians(lat)
            dphi, dlambda = radians(lat - zone.lat), radians(lon - zone.lon)
            a = sin(dphi / 2) ** 2 + cos(phi1) * cos(phi2) * sin(dlambda / 2) ** 2
            if 2 * 6371.0 * asin(sqrt(a)) <= zone.rayon_km:
                _remplir(annonce, geo)
                return True
    return False


def _remplir(annonce: AnnonceBrute, geo: dict[str, Any]) -> None:
    annonce.lat = geo.get("lat")
    annonce.lon = geo.get("lon")
    annonce.code_insee = geo.get("code_insee")
    annonce.ville = geo.get("ville") or annonce.ville


async def _collecter(zones: list[ZoneGeo]) -> list[AnnonceBrute]:
    if not zones:
        return []
    annonces: dict[str, AnnonceBrute] = {}
    for agence in AGENCES:
        parseur = MOTEURS[agence.moteur]
        for page in range(1, 3):
            url_page = PAGE_SUIVANTE[agence.moteur](agence.url, page) if page > 1 else agence.url
            html = await get_text_lenient(url_page)
            trouvees = parseur(html, agence.url)
            nouveaux = 0
            for annonce in trouvees:
                annonce.source = agence.nom
                if annonce.id_source not in annonces:
                    annonces[annonce.id_source] = annonce
                    nouveaux += 1
            if page == 1 and not trouvees:
                break
            if page > 1 and nouveaux == 0:
                break
    geos = await _villes_geo(list(annonces.values()))
    return [annonce for annonce in annonces.values() if _localiser(annonce, zones, geos)]


async def collecter_agences(zones: list[ZoneGeo]) -> ResultatCollecte:
    return await collecte_protégée("agences", lambda: _collecter(zones))
