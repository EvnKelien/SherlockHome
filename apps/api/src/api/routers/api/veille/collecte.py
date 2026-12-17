"""Manual trigger of the daily collection."""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from ._deps import SessionDep

router = APIRouter(tags=["collecte"])


class CollecteLancee(BaseModel):
    execution_id: str | None
    message: str


@router.post("", operation_id="lancer_collecte")
async def lancer_collecte(session: SessionDep, dry_run: bool = False) -> CollecteLancee:
    del session  # the router needs a live database dependency, but the call goes to the worker
    try:
        from mistralai_capabilities.workflows.client import start_workflow
        from worker.workflows.veille_immobiliere import VeilleImmobiliere, VeilleInput

        run = await start_workflow(
            VeilleImmobiliere,
            VeilleInput(dry_run=dry_run),
            wait_for_result=False,
        )
    except Exception as exc:  # noqa: BLE001 - report the trigger failure, keep the API up
        raise HTTPException(503, f"déclenchement impossible: {exc}") from exc
    return CollecteLancee(execution_id=run.execution_id, message="collecte lancée")
