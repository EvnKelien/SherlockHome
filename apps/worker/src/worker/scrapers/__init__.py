"""Scrapers for the veille's sources: one module per site, pure parsers plus thin fetchers.

A scraper module exposes ``parse_listing(html)`` (the search page's annonce cards) and
``parse_detail(html)`` (one annonce's page, for the fields the card lacks). The fetches
belong to the workflow's activities; the parsers here are pure functions the tests cover.
"""

from collections.abc import Callable

from .http import AnnonceBrute
from .ladresse import parse_detail as ladresse_parse_detail, parse_listing as ladresse_parse_listing
from .lavisite import parse_detail as lavisite_parse_detail, parse_listing as lavisite_parse_listing

type ParseListing = Callable[[str], list[AnnonceBrute]]
type ParseDetail = Callable[[str], dict[str, object]]


class Scraper:
    """One source's parsers: the listing page and the detail page."""

    def __init__(self, parse_listing: ParseListing, parse_detail: ParseDetail) -> None:
        self.parse_listing = parse_listing
        self.parse_detail = parse_detail


SCRAPERS: dict[str, Scraper] = {
    "lavisite": Scraper(lavisite_parse_listing, lavisite_parse_detail),
    "ladresse": Scraper(ladresse_parse_listing, ladresse_parse_detail),
}

__all__ = ["SCRAPERS", "ParseDetail", "ParseListing", "Scraper"]
