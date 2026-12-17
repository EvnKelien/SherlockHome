from worker.veille.domain import AnnonceBrute, ResultatCollecte
from worker.veille.fingerprint import fingerprint_annonce
from worker.veille.sources.dvf import _vente
from worker.veille.sources.pap import _annonce_depuis_ld
from worker.veille.zone_geo import ZoneGeo

ZONE_NANTES = ZoneGeo(
    id=1, nom="Nantes", type_zone="commune", code_insee="44109", lat=47.2184, lon=-1.5536
)

ROW_MAISON = {
    "nature_mutation": "Vente",
    "type_local": "Maison",
    "valeur_fonciere": "250000",
    "date_mutation": "2025-03-04",
    "surface_reelle_bati": "95",
    "surface_terrain": "400",
    "nombre_pieces_principales": "5",
    "adresse_numero": "12",
    "adresse_suffixe": "",
    "adresse_nom_voie": "RUE DU MARCHE",
    "code_commune": "44109",
    "nom_commune": "Nantes",
    "latitude": "47.2184",
    "longitude": "-1.5536",
    "id_mutation": "2025-1",
}


def test_meme_bien_sur_deux_sources_meme_fingerprint() -> None:
    fp1 = fingerprint_annonce(
        rue="12 Rue du Marché", code_insee="44109", ville="Nantes", surface_m2=100.2, nb_pieces=5
    )
    fp2 = fingerprint_annonce(
        rue="12 rue du marché", code_insee="44109", ville="NANTES", surface_m2=100.4, nb_pieces=5
    )
    assert fp1 == fp2


def test_biens_differents_fingerprints_differents() -> None:
    fp1 = fingerprint_annonce(rue="12 rue du marché", code_insee="44109", ville="Nantes", surface_m2=100, nb_pieces=5)
    fp2 = fingerprint_annonce(rue="13 rue du marché", code_insee="44109", ville="Nantes", surface_m2=100, nb_pieces=5)
    assert fp1 != fp2


async def test_collecte_en_echec_est_contenue() -> None:
    from worker.veille.sources._commun import collecte_protégée

    async def _echec() -> list[AnnonceBrute]:
        raise RuntimeError("boom")

    resultat = await collecte_protégée("test", _echec)
    assert isinstance(resultat, ResultatCollecte)
    assert resultat.source == "test"
    assert resultat.erreur is not None and "boom" in resultat.erreur


def test_vente_dvf_maison_parsee() -> None:
    vente = _vente(ROW_MAISON)
    assert vente is not None
    assert vente.prix_eur == 250000
    assert vente.code_insee == "44109"
    assert vente.rue == "12 RUE DU MARCHE"
    assert vente.surface_batie_m2 == 95


def test_vente_dvf_non_maison_rejetee() -> None:
    assert _vente({**ROW_MAISON, "type_local": "Appartement"}) is None
    assert _vente({**ROW_MAISON, "nature_mutation": "Vente terrain"}) is None


def test_annonce_pap_json_ld() -> None:
    item = {
        "@type": "SingleFamilyResidence",
        "name": "Maison 5 pièces 100 m²",
        "url": "https://www.pap.fr/annonce/vente-maison-g12345",
        "floorSize": {"value": 100},
        "numberOfRooms": 5,
        "offers": {"price": 250000, "priceCurrency": "EUR"},
        "address": {"streetAddress": "12 rue du Marché", "addressLocality": "Nantes"},
    }
    annonce = _annonce_depuis_ld(item, ZONE_NANTES)
    assert annonce is not None
    assert annonce.prix_eur == 250000
    assert annonce.code_insee == "44109"
