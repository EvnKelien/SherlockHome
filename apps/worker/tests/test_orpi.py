import json

from worker.veille.sources.orpi import _annonce, _blob
from worker.veille.zone_geo import ZoneGeo

ZONE_ANGERS = ZoneGeo(
    id=1, nom="Angers", type_zone="commune", code_insee="49007", lat=47.45, lon=-0.61
)

ITEM_MAISON = {
    "id": 1525558,
    "slug": "maison-t5-angers-49000-3e86e3e8-b1ae-4636-aa28-9b2d6d165736",
    "price": 380000,
    "surface": 130.0,
    "nbRooms": 5,
    "transaction": "buy",
    "type": "maison",
    "project": False,
    "city": {"id": 49007, "name": "Angers", "slug": "angers"},
    "latitude": 47.4599068,
    "longitude": -0.6129251,
}


def test_annonce_orpi_parsee() -> None:
    annonce = _annonce(ITEM_MAISON, ZONE_ANGERS)
    assert annonce is not None
    assert annonce.source == "orpi"
    assert annonce.id_source == "1525558"
    assert annonce.prix_eur == 380000.0
    assert annonce.surface_m2 == 130.0
    assert annonce.nb_pieces == 5
    assert annonce.code_insee == "49007"
    assert annonce.ville == "Angers"
    assert annonce.lat == 47.4599068
    assert annonce.url == "https://www.orpi.com/annonce-vente-maison-t5-angers-49000-3e86e3e8-b1ae-4636-aa28-9b2d6d165736/"


def test_annonce_orpi_neuf_et_non_maison_rejetees() -> None:
    assert _annonce({**ITEM_MAISON, "project": True}, ZONE_ANGERS) is None
    assert _annonce({**ITEM_MAISON, "type": "appartement"}, ZONE_ANGERS) is None
    assert _annonce({**ITEM_MAISON, "transaction": "rent"}, ZONE_ANGERS) is None
    assert _annonce({**ITEM_MAISON, "price": None}, ZONE_ANGERS) is None


def test_blob_orpi_lu_dans_le_html() -> None:
    html = (
        "<html><body>"
        '<script type="application/json" id="estate-result-data">'
        + json.dumps({"items": [ITEM_MAISON], "count": 1})
        + "</script></body></html>"
    )
    data = _blob(html)
    assert data["count"] == 1
    annonce = _annonce(data["items"][0], ZONE_ANGERS)
    assert annonce is not None and annonce.prix_eur == 380000.0


def test_blob_absent_leve() -> None:
    import pytest

    with pytest.raises(ValueError, match="introuvables"):
        _blob("<html><body></body></html>")
