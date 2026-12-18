"""Triggering and reading the veille's runs."""

from datetime import datetime

from pydantic import BaseModel, Field
from fastapi import APIRouter

from db.accessors.collecte_run import list_runs
from db.models.collecte_run import CollecteRun
from env.workflows import env as workflows_env

from api.session import SessionDep

router = APIRouter(tags=["collecte"])


class DemandeCollecte(BaseModel):
    dry_run: bool = Field(default=False)


class CollecteLue(BaseModel):
    id: int | None
    started_at: datetime | None
    finished_at: datetime | None
    dry_run: bool
    statut: str
    nb_annonces_vues: int
    nb_annonces_nouvelles: int
    nb_annonces_filtrees: int
    resume: str


@router.get("/runs")
async def get_runs(session: SessionDep, limit: int = 30) -> list[CollecteLue]:
    rows = await list_runs(session, limit=limit)
    return [_lu(row) for row in rows]


@router.post("")
async def post_collecte(session: SessionDep, demande: DemandeCollecte) -> dict:
    """Start one run of veille_immobiliere on the app's worker deployment."""
    from mistralai_capabilities.workflows.client import get_client

    client = await get_client()
    run = await client.workflows.execute_workflow_async(
        workflow_identifier="veille_immobiliere",
        input={"dry_run": demande.dry_run},
        deployment_name=workflows_env.deployment_name,
    )
    return {"ok": True, "execution_id": getattr(run, "execution_id", None)}


def _lu(row: CollecteRun) -> CollecteLue:
    return CollecteLue(
        id=row.id,
        started_at=row.started_at,
        finished_at=row.finished_at,
        dry_run=row.dry_run,
        statut=row.statut,
        nb_annonces_vues=row.nb_annonces_vues,
        nb_annonces_nouvelles=row.nb_annonces_nouvelles,
        nb_annonces_filtrees=row.nb_annonces_filtrees,
        resume=row.resume,
    )
