"""Local Angers agencies: their engines render listings server-side, so plain HTML is enough.

Five agencies over four engines — GLI/office2 (La Réussite, Côté Immobilier, Laurendeau),
La Boîte Immo (La Maison Angevine), Etoile Immobilière's own stack and the WordPress theme
behind La Visite. Antoine Immobilier (JS-only), Delanjou (no listing links) and Nestenn
(broken) stay out. Only existing houses are kept: new-build sections (`neuf`, `programme`,
`vefa`) are rejected, and a listing is kept only when its city (BAN-geocoded, one call per
distinct city per run) falls inside a watched zone. The city comes from the listing URL
slug wherever the engine puts one there — card text can bleed across cards.
"""

import re
from dataclasses import dataclass
from typing import Any
from urllib.parse import urljoin, quote

from worker.veille.domain import AnnonceBrute, ResultatCollecte
from worker.veille.http import get_text_lenient
from worker.veille.sources._commun import collecte_protégée
from worker.veille.zone_geo import ZoneGeo

NEUF = re.compile(r"(?:^|/|-)(?:neuf|programme|vefa)(?:/|-|\.|$)", re.IGNORECASE)
FENETRE_MAX = 4000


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
    Agence("la-visite", "welko", "https://www.lavisite.immo/nos-biens-achat-vente-location-gestion-locative/"),
)


def _texte(fragment: str) -> str:
    texte = re.sub(r"<[^>]+>", " ", fragment)
    return re.sub(r"\s+", " ", texte).strip()


def _nombre(texte: str | None) -> float | None:
    if not texte:
        return None
    brut = texte.strip().replace("\u00a0", "").replace(" ", "").replace(",", ".")
    try:
        return float(brut)
    except ValueError:
        return None


def _ville_du_slug(ville: str) -> str:
    """`1-angers` -> `angers`: URL slugs never bleed across cards, unlike card text."""
    return re.sub(r"^\d+-", "", ville).strip()


def _fenetres(html: str, motif: re.Pattern[str], *, groupe_id: int = 1) -> list[tuple[re.Match[str], str]]:
    """Slice the page into per-listing windows: one match to the next distinct match."""
    matches = list(motif.finditer(html))
    fenetres: list[tuple[re.Match[str], str]] = []
    vues: set[str] = set()
    for index, match in enumerate(matches):
        if match.group(groupe_id) in vues:
            continue
        vues.add(match.group(groupe_id))
        fin = matches[index + 1].start() if index + 1 < len(matches) else match.end() + FENETRE_MAX
        fenetres.append((match, html[match.end() : min(fin, match.end() + FENETRE_MAX)]))
    return fenetres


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
    motif = re.compile(r'href="(/vente/[\w-]+/([\w-]+)/1-maison/[\w-]+/(\d+)-[\w-]+/)"')
    annonces: list[AnnonceBrute] = []
    for match, fenetre in _fenetres(html, motif):
        if NEUF.search(match.group(1)):
            continue
        texte = _texte(fenetre)
        prix_match = re.search(r"(\d[\d\s]{2,12})\s*€", texte)
        prix = _nombre(prix_match.group(1)) if prix_match else None
        if not prix:
            continue
        pieces = re.search(r"(\d+)\s*pi[èe]ces?", texte)
        surface = re.search(r"(\d+(?:[.,]\d+)?)\s*m[²2]?", texte[pieces.end() :]) if pieces else None
        titre_match = re.search(r'link-bloc">\s*(.*?)\s*</a>', fenetre, re.DOTALL)
        annonces.append(
            AnnonceBrute(
                source="agence",
                id_source=f"mav-{match.group(3)}",
                titre=_texte(titre_match.group(1)) or None,
                type_bien="maison",
                surface_m2=_nombre(surface.group(1)) if surface else None,
                nb_pieces=int(pieces.group(1)) if pieces else None,
                prix_eur=prix,
                ville=_ville_du_slug(match.group(2)).replace("-", " "),
                url=urljoin(base_url, match.group(1)),
            )
        )
    return annonces


def _annonces_etoile(html: str, base_url: str) -> list[AnnonceBrute]:
    motif = re.compile(r'href="(/vente/\d+-([\w-]+)/maison/[\w-]+/(\d+)-[\w-]+/)"')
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
            re.search(r"(\d+(?:[.,]\d+)?)\s*m[²2]?\s*(?:-|–)\s*$", texte[: prix_match.start()])
            or re.search(r"(\d+(?:[.,]\d+)?)\s*m[²2]?", texte[prix_match.start() :][:40])
        ) if prix_match else None
        pieces = re.search(r"/t(\d+)/", match.group(1))
        annonces.append(
            AnnonceBrute(
                source="agence",
                id_source=f"etoile-{match.group(3)}",
                titre=match.group(1).rstrip("/").rsplit("/", 1)[-1].split("-", 1)[-1].replace("-", " "),
                type_bien="maison",
                surface_m2=_nombre(surface.group(1)) if surface else None,
                nb_pieces=int(pieces.group(1)) if pieces else None,
                prix_eur=prix,
                ville=_ville_du_slug(match.group(2)).replace("-", " "),
                url=urljoin(base_url, match.group(1)),
            )
        )
    return annonces


def _annonces_welko(html: str, base_url: str, ville_forcee: str | None = None) -> list[AnnonceBrute]:
    """La Visite (theme Welko): `card_estate` anchors, type and deal in badge labels."""
    motif = re.compile(r'class="card_estate" href="(https://www\.lavisite\.immo/bien/[^"]+)"')
    annonces: list[AnnonceBrute] = []
    for match, fenetre in _fenetres(html, motif):
        if 'label bg-blue">Achat<' not in fenetre or 'label bg-ocre">Maison<' not in fenetre:
            continue
        if NEUF.search(fenetre[:400]):
            continue
        texte = _texte(fenetre)
        prix_match = re.search(r"(\d[\d\s]{2,12})\s*€", texte)
        prix = _nombre(prix_match.group(1)) if prix_match else None
        if not prix:
            continue
        pieces = re.search(r"(\d+)\s*Pi[èe]ce\(s\)", texte)
        surface = re.search(r"(\d+(?:[.,]\d+)?)\s*m²", texte)
        titre = re.search(r'<h3 class="title[^"]*">(.*?)</h3>', fenetre, re.DOTALL)
        ville = re.search(r"<address[^>]*>(.*?)</address>", fenetre, re.DOTALL)
        identifiant = match.group(1).rstrip("/").rsplit("/", 1)[-1]
        annonces.append(
            AnnonceBrute(
                source="agence",
                id_source=f"visite-{identifiant}",
                titre=_texte(titre.group(1)) or None,
                type_bien="maison",
                surface_m2=_nombre(surface.group(1)) if surface else None,
                nb_pieces=int(pieces.group(1)) if pieces else None,
                prix_eur=prix,
                ville=_texte(ville.group(1)) or ville_forcee,
                url=match.group(1),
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

WELKO_VILLES_MAX = 30
WELKO_PAGES_MAX = 6


def _villes_welko(html: str) -> list[str]:
    """The site's own city filter links, a ready-made list of the towns they sell in."""
    villes = list(dict.fromkeys(re.findall(r"f_where=([^&\"']+)", html)))
    return villes[:WELKO_VILLES_MAX]


async def _collecter_welko(agence: Agence, zones: list[ZoneGeo]) -> list[AnnonceBrute]:
    base = await get_text_lenient(agence.url)
    annonces: dict[str, AnnonceBrute] = {}
    for ville in _villes_welko(base):
        from urllib.parse import unquote

        nom_ville = unquote(ville)
        for page in range(1, WELKO_PAGES_MAX + 1):
            suffix = f"?f_where={quote(nom_ville)}" if page == 1 else f"/page/{page}/?f_where={quote(nom_ville)}"
            html = await get_text_lenient(f"{agence.url}{'' if page == 1 else ''}{suffix}")
            trouvees = _annonces_welko(html, agence.url, ville_forcee=nom_ville)
            nouveaux = 0
            for annonce in trouvees:
                annonce.source = agence.nom
                if annonce.id_source not in annonces:
                    annonces[annonce.id_source] = annonce
                    nouveaux += 1
            if nouveaux == 0:
                break
    return list(annonces.values())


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


async def _collecter_agence(agence: Agence, zones: list[ZoneGeo]) -> list[AnnonceBrute]:
    if not zones:
        return []
    if agence.moteur == "welko":
        annonces = await _collecter_welko(agence, zones)
    else:
        parseur = MOTEURS[agence.moteur]
        annonces_dict: dict[str, AnnonceBrute] = {}
        for page in range(1, 3):
            url_page = PAGE_SUIVANTE[agence.moteur](agence.url, page) if page > 1 else agence.url
            html = await get_text_lenient(url_page)
            trouvees = parseur(html, agence.url)
            nouveaux = 0
            for annonce in trouvees:
                annonce.source = agence.nom
                if annonce.id_source not in annonces_dict:
                    annonces_dict[annonce.id_source] = annonce
                    nouveaux += 1
            if page == 1 and not trouvees:
                break
            if page > 1 and nouveaux == 0:
                break
        annonces = list(annonces_dict.values())
    geos = await _villes_geo(annonces)
    return [annonce for annonce in annonces if _localiser(annonce, zones, geos)]


async def collecter_agences(zones: list[ZoneGeo]) -> list[ResultatCollecte]:
    """One result per agency, so the dashboard shows exactly who answered and who failed."""

    async def collecte(nom: str) -> list[AnnonceBrute]:
        agence = next(a for a in AGENCES if a.nom == nom)
        return await _collecter_agence(agence, zones)

    return [
        await collecte_protégée(agence.nom, lambda nom=agence.nom: collecte(nom))
        for agence in AGENCES
    ]
