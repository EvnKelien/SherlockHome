"""The deterministic filter: the criteria decide, nothing else."""

from datetime import date

from db.models.critere import Critere
from db.models.zone import Zone

from worker.filtrage import matches_criteria, matches_zones
from worker.scrapers.http import AnnonceBrute


def _critere(**overrides: object) -> Critere:
    defaults: dict = {
        "id": 1,
        "type_bien": "maison",
        "prix_max_eur": 330_000,
        "surface_min_m2": 100.0,
        "terrain_min_m2": 200.0,
        "neuf_autorise": False,
    }
    defaults.update(overrides)
    return Critere(**defaults)


def _annonce(**overrides: object) -> AnnonceBrute:
    defaults: dict = {
        "reference_externe": "1",
        "url": "https://exemple.fr/bien/1",
        "commune": "Angers",
        "type_bien": "Maison",
        "prix_eur": 300_000,
        "surface_m2": 120.0,
        "terrain_m2": 250.0,
        "neuf": False,
    }
    defaults.update(overrides)
    return AnnonceBrute(**defaults)


def test_accepts_a_matching_maison() -> None:
    assert matches_criteria(_annonce(), _critere()).accepted


def test_rejects_on_each_criterion() -> None:
    assert not matches_criteria(_annonce(type_bien="Appartement"), _critere()).accepted
    assert not matches_criteria(_annonce(prix_eur=330_001), _critere()).accepted
    assert not matches_criteria(_annonce(surface_m2=99.0), _critere()).accepted
    assert not matches_criteria(_annonce(terrain_m2=199.0), _critere()).accepted
    assert not matches_criteria(_annonce(neuf=True), _critere()).accepted


def test_missing_terrain_is_never_a_rejection() -> None:
    verdict = matches_criteria(_annonce(terrain_m2=None), _critere())
    assert verdict.accepted
    assert verdict.terrain_ok is None


def test_no_terrain_minimum_accepts_anything() -> None:
    critere = _critere(terrain_min_m2=None)
    assert matches_criteria(_annonce(terrain_m2=None), critere).terrain_ok is None


def test_commune_zone_matches_by_name() -> None:
    zones = [Zone(id=1, nom="Angers", type_zone="commune")]
    assert matches_zones(_annonce(commune="Angers"), zones) is zones[0]
    assert matches_zones(_annonce(commune="Trélazé"), zones) is None


def test_rayon_zone_matches_inside_the_disc() -> None:
    zone = Zone(id=1, nom="Secteur", type_zone="rayon", latitude=47.4736, longitude=-0.5542, rayon_m=2000)
    inside = matches_zones(
        _annonce(), [zone], annonce_lat=47.48, annonce_lon=-0.56
    )
    assert inside is zone
    assert matches_zones(_annonce(), [zone], annonce_lat=47.60, annonce_lon=-0.30) is None


def test_rayon_zone_falls_back_to_the_commune_of_the_zone_address() -> None:
    zone = Zone(id=1, nom="Secteur", type_zone="rayon", latitude=47.4736, longitude=-0.5542,
                rayon_m=2000, adresse="Angers")
    assert matches_zones(_annonce(commune="Angers"), [zone]) is zone


def test_inactive_zones_never_match() -> None:
    zones = [Zone(id=1, nom="Angers", type_zone="commune", active=False)]
    assert matches_zones(_annonce(commune="Angers"), zones) is None
