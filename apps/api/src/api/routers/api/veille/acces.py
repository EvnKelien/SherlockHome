"""The simple-code access lock: one shared code the buyer can hand to a trusted third party.

The code itself lives in the `VEILLE_CODE` environment variable (a Studio secret); the
cookie stores only its hash, so a stolen cookie never reveals the code. When the variable
is unset the whole subtree stays open — the app is personal again, with no login screen.
"""

import hashlib
import os

from fastapi import APIRouter, HTTPException, Request, Response
from pydantic import BaseModel

from ._deps import SessionDep

router = APIRouter(tags=["acces"])

COOKIE = "veille_acces"


def empreinte_code() -> str | None:
    code = os.environ.get("VEILLE_CODE", "").strip()
    if not code:
        return None
    return hashlib.sha256(f"sherlockhome:{code}".encode()).hexdigest()


class AccesRequete(BaseModel):
    model_config = {"hide_input_in_errors": True}

    code: str


class AccesLecture(BaseModel):
    protege: bool
    actif: bool


@router.get("", operation_id="lire_acces")
async def lire_acces(request: Request) -> AccesLecture:
    empreinte = empreinte_code()
    return AccesLecture(
        protege=empreinte is not None,
        actif=empreinte is not None and request.cookies.get(COOKIE, "") == empreinte,
    )


@router.post("", operation_id="ouvrir_acces")
async def ouvrir_acces(
    session: SessionDep, requete: AccesRequete, response: Response
) -> AccesLecture:
    del session
    empreinte = empreinte_code()
    if empreinte is None:
        return AccesLecture(protege=False, actif=True)
    if hashlib.sha256(f"sherlockhome:{requete.code.strip()}".encode()).hexdigest() != empreinte:
        raise HTTPException(status_code=401, detail="code incorrect")
    response.set_cookie(
        COOKIE,
        empreinte,
        max_age=60 * 60 * 24 * 30,
        httponly=True,
        samesite="lax",
        secure=True,
    )
    return AccesLecture(protege=True, actif=True)
