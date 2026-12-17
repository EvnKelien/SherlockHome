"""Stable cross-source identity for a listing, from its address and physical attributes."""

import hashlib
import re


def _normaliser(texte: str | None) -> str:
    texte = (texte or "").lower().strip()
    texte = re.sub(r"[éèêë]", "e", texte)
    texte = re.sub(r"[àâä]", "a", texte)
    texte = re.sub(r"[îï]", "i", texte)
    texte = re.sub(r"[ôö]", "o", texte)
    texte = re.sub(r"[ûü]", "u", texte)
    texte = re.sub(r"[ç]", "c", texte)
    texte = re.sub(r"\b(saint|ste|st)\b", r"\1", texte)
    texte = re.sub(r"[^a-z0-9]+", " ", texte)
    return re.sub(r"\s+", " ", texte).strip()


def fingerprint_annonce(
    *,
    rue: str | None,
    code_insee: str | None,
    ville: str | None,
    surface_m2: float | None,
    nb_pieces: int | None,
) -> str:
    """Same physical house seen on two sites (or re-published) gets the same fingerprint.

    The street-level address carries most of the identity; surface (rounded) and rooms
    disambiguate buildings split into several listings.
    """
    identite = "|".join(
        [
            _normaliser(rue),
            (code_insee or "").strip(),
            _normaliser(ville),
            f"{round(surface_m2)}" if surface_m2 else "",
            f"{nb_pieces}" if nb_pieces else "",
        ]
    )
    return hashlib.sha1(identite.encode()).hexdigest()
