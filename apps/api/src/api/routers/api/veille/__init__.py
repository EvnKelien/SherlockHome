"""Veille immobilière routes: the whole subtree sits behind the simple-code access lock.

A personal, single-user app: the code (`VEILLE_CODE`, unset by default) is optional, and
the login endpoints (`acces`) stay reachable so the lock can be opened at all.
"""

from fastapi import Depends, HTTPException, params, Request

from .acces import COOKIE, empreinte_code


async def _garder(request: Request) -> None:
    empreinte = empreinte_code()
    if empreinte is None:
        return
    if request.url.path.rstrip("/").endswith("/acces"):
        return
    if request.cookies.get(COOKIE, "") == empreinte:
        return
    raise HTTPException(status_code=401, detail="code d'accès requis")


dependencies: tuple[params.Depends, ...] = (Depends(_garder),)
