"""The parsers, against real page fixtures saved when the scrapers were built."""

from pathlib import Path

from worker.scrapers import SCRAPERS
from worker.scrapers import dvf as dvf_scraper
from worker.scrapers import taux as taux_scraper

FIXTURES = Path(__file__).parent / "fixtures"


def read(name: str) -> str:
    return (FIXTURES / name).read_text()


class TestLaVisite:
    def test_listing_reads_the_cards(self) -> None:
        annonces = SCRAPERS["lavisite"].parse_listing(read("lavisite_listing.html"))
        assert len(annonces) == 6
        maison = next(a for a in annonces if a.prix_eur == 549900)
        assert maison.type_bien == "Maison"
        assert maison.reference_externe == "683"
        assert maison.surface_m2 == 125.0
        assert maison.nb_pieces == 6
        assert maison.commune == "Angers"
        assert maison.url == "https://www.lavisite.immo/bien/683/"

    def test_listing_skips_rentals(self) -> None:
        annonces = SCRAPERS["lavisite"].parse_listing(read("lavisite_listing.html"))
        assert all(a.prix_eur is not None for a in annonces)

    def test_detail_reads_the_terrain(self) -> None:
        detail = SCRAPERS["lavisite"].parse_detail(read("lavisite_detail.html"))
        assert detail["terrain_m2"] == 225.0
        assert detail["neuf"] is False


class TestLAdresse:
    def test_listing_reads_the_cards(self) -> None:
        annonces = SCRAPERS["ladresse"].parse_listing(read("ladresse_listing.html"))
        assert len(annonces) == 4
        first = next(a for a in annonces if a.reference_externe == "14731074")
        assert first.prix_eur == 327900
        assert first.surface_m2 == 88.16
        assert first.nb_pieces == 4
        assert first.commune == "Angers"
        assert first.type_bien == "Maison"
        assert first.url.endswith("/annonce/achat/maison/angers-49100/14731074")

    def test_detail_reads_the_terrain(self) -> None:
        detail = SCRAPERS["ladresse"].parse_detail(read("ladresse_detail.html"))
        assert detail["terrain_m2"] == 325.0
        assert detail["titre"]


class TestTaux:
    def test_barometre_summary_is_parsed(self) -> None:
        html = (
            "Les taux de crédit immobilier continuent de monter doucement en ce mois de "
            "décembre : 3,55 % sur 15 ans, 3,80 % sur 20 ans et 3,90 % sur 25 ans."
        )
        taux = taux_scraper.parse_barometre(html)
        assert taux is not None
        assert taux.taux_15_ans == 3.55
        assert taux.taux_20_ans == 3.80
        assert taux.taux_25_ans == 3.90

    def test_no_summary_gives_none(self) -> None:
        assert taux_scraper.parse_barometre("<html>rien ici</html>") is None


class TestDvf:
    CSV = (
        "id_mutation,date_mutation,nature_mutation,valeur_fonciere,adresse_numero,adresse_nom_voie,"
        "code_commune,nom_commune,type_local,surface_reelle_bati,surface_terrain,latitude,longitude\n"
        "2024-1,2024-03-15,Vente,300000,12,rue des Lilas,49007,Angers,Maison,120.0,250.0,-0.55,47.47\n"
        "2024-1,2024-03-15,Vente,300000,12,rue des Lilas,49007,Angers,,120.0,,\n"
        "2024-2,2024-04-02,Vente,180000,3,avenue du Parc,49007,Angers,Appartement,60.0,,\n"
        "2024-3,2024-05-01,Vente,,5,rue du Nord,49007,Angers,Maison,100.0,,\n"
    )

    def test_keeps_one_maison_per_mutation(self) -> None:
        ventes = dvf_scraper.parse_commune_csv(self.CSV, code_insee="49007", source_dvf="test")
        assert len(ventes) == 1
        vente = ventes[0]
        assert vente["id_mutation"] == "2024-1"
        assert vente["prix_eur"] == 300000
        assert vente["surface_m2"] == 120.0
        assert vente["prix_m2"] == 2500.0
        assert vente["adresse"] == "12 rue des Lilas"

    def test_empty_csv_gives_no_vente(self) -> None:
        assert dvf_scraper.parse_commune_csv("id_mutation\n", code_insee="49007", source_dvf="test") == []
