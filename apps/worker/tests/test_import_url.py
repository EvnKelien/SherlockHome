from worker.veille.import_url import (
    annonce_depuis_html,
    id_depuis_url,
    source_depuis_url,
)

LD_JSON = """
<html><head>
<script type="application/ld+json">{"@context":"https://schema.org","@type":"Product",
"name":"Maison 95 m2 Angers","offers":{"@type":"Offer","price":" 269 000 ","priceCurrency":"EUR"},
"floorSize":{"value":95.4},"numberOfRooms":5,
"address":{"@type":"PostalAddress","streetAddress":"12 rue de la Picoterie","addressLocality":"Beaucouzé"},
"geo":{"latitude":47.45,"longitude":-0.72},"url":"https://www.seloger.com/annonces/x-123456789.htm"}</script>
</head></html>
"""

PAGE_META = """
<html><head><title>Maison Angers</title>
<meta property="og:title" content="Maison de ville 120 m²">
<meta property="product:price:amount" content="185500">
</head><body></body></html>
"""


def test_source_reconnue_pour_les_quatre_sites() -> None:
    assert source_depuis_url("https://www.seloger.com/annonces/a-1.htm") == "seloger"
    assert source_depuis_url("https://www.leboncoin.fr/ad/ventes_immobilieres/2866405593.htm") == "leboncoin"
    assert source_depuis_url("https://www.pap.fr/annonce/maison-a-1") == "pap"
    assert source_depuis_url("https://www.bienici.com/annonce/maison-123.html") == "bienici"


def test_site_inconnu_refuse() -> None:
    import pytest

    with pytest.raises(ValueError, match="non pris en charge"):
        source_depuis_url("https://www.example.com/annonce/1")


def test_identifiant_dernier_groupe_de_chiffres() -> None:
    assert id_depuis_url("https://www.leboncoin.fr/ad/ventes_immobilieres/2866405593.htm") == "2866405593"
    assert id_depuis_url("https://www.seloger.com/annonces/vente-maison-49007-123456789.htm") == "123456789"
    import pytest

    with pytest.raises(ValueError, match="identifiant"):
        id_depuis_url("https://www.seloger.com/annonces/sans-numero.htm")


def test_lecture_depuis_json_ld() -> None:
    annonce = annonce_depuis_html(LD_JSON, "https://www.seloger.com/annonces/vente-123456789.htm")
    assert annonce.source == "seloger"
    assert annonce.id_source == "123456789"
    assert annonce.prix_eur == 269000.0
    assert annonce.surface_m2 == 95.4
    assert annonce.nb_pieces == 5
    assert annonce.ville == "Beaucouzé"
    assert annonce.rue == "12 rue de la Picoterie"
    assert annonce.lat == 47.45


def test_repli_sur_les_meta_open_graph() -> None:
    annonce = annonce_depuis_html(PAGE_META, "https://www.leboncoin.fr/ad/ventes_immobilieres/2866405593.htm")
    assert annonce.source == "leboncoin"
    assert annonce.id_source == "2866405593"
    assert annonce.prix_eur == 185500.0
    assert annonce.surface_m2 == 120.0
    assert annonce.titre == "Maison de ville 120 m²"


def test_page_sans_prix_refusee() -> None:
    import pytest

    with pytest.raises(ValueError, match="prix introuvable"):
        annonce_depuis_html("<html><body>Rien ici</body></html>", "https://www.pap.fr/annonce/a-123456")


def test_annonce_neuf_refusee_avant_tout_appel() -> None:
    import pytest

    with pytest.raises(ValueError, match="neuf"):
        source_et_annonce_neuf("https://www.seloger.com/annonces/neuf/programme-angera-123456789.htm")


def source_et_annonce_neuf(url: str) -> None:
    from worker.veille.import_url import refuser_neuf

    refuser_neuf(url)
