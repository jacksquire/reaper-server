"""Webhook endpoints for client approvals and external triggers."""

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from reaper.core.database import get_db
from reaper.agents.orchestrator import ReaperOrchestrator

router = APIRouter()


class ApprovalRequest(BaseModel):
    """Client approval request."""
    token: str | None = None


class RejectionRequest(BaseModel):
    """Client rejection request."""
    reason: str = ""
    token: str | None = None


@router.post("/approve-decision/{decision_id}")
async def approve_decision(
    decision_id: int,
    request: ApprovalRequest = ApprovalRequest(),
):
    """
    Approve a pending decision.

    Called when client clicks approve link in email.
    """
    # TODO: Validate token for security
    orchestrator = ReaperOrchestrator()
    success = await orchestrator.approve_decision(decision_id)

    if not success:
        raise HTTPException(
            status_code=400,
            detail="Decision not found or already processed",
        )

    return {
        "status": "approved",
        "decision_id": decision_id,
        "message": "Decision approved. Experiment will be deployed shortly.",
    }


@router.post("/reject-decision/{decision_id}")
async def reject_decision(
    decision_id: int,
    request: RejectionRequest = RejectionRequest(),
):
    """
    Reject a pending decision.

    Called when client clicks reject link in email.
    """
    orchestrator = ReaperOrchestrator()
    success = await orchestrator.reject_decision(decision_id, request.reason)

    if not success:
        raise HTTPException(
            status_code=400,
            detail="Decision not found or already processed",
        )

    return {
        "status": "rejected",
        "decision_id": decision_id,
        "message": "Decision rejected. We'll generate new recommendations.",
    }


@router.post("/trigger-sync/{client_id}/{source_type}")
async def trigger_sync(
    client_id: str,
    source_type: str,
):
    """
    Manually trigger a data sync.

    Useful for testing or forcing immediate sync.
    """
    from reaper.core.celery_app import celery_app

    # Map source type to task
    task_map = {
        "youtube": "reaper.workers.sync_worker.sync_youtube_task",
        "ga4": "reaper.workers.sync_worker.sync_ga4_task",
        "attio": "reaper.workers.sync_worker.sync_attio_task",
    }

    task_name = task_map.get(source_type)
    if not task_name:
        raise HTTPException(
            status_code=400,
            detail=f"Unknown source type: {source_type}",
        )

    # Queue the task
    task = celery_app.send_task(task_name, args=[client_id])

    return {
        "status": "queued",
        "task_id": task.id,
        "client_id": client_id,
        "source_type": source_type,
    }


@router.post("/trigger-analysis/{client_id}")
async def trigger_analysis(client_id: str):
    """
    Manually trigger marketing strategist analysis.
    """
    from reaper.agents.marketing_strategist import MarketingStrategist

    strategist = MarketingStrategist()
    hypotheses = await strategist.analyze_client(client_id)

    return {
        "status": "completed",
        "client_id": client_id,
        "hypotheses_generated": len(hypotheses),
    }


@router.post("/trigger-reaper/{client_id}")
async def trigger_reaper(client_id: str):
    """
    Manually trigger Reaper daily cycle.
    """
    orchestrator = ReaperOrchestrator()
    decision = await orchestrator.run_daily_cycle(client_id)

    if decision:
        return {
            "status": "decision_created",
            "client_id": client_id,
            "decision_id": decision.id,
            "title": decision.title,
        }
    else:
        return {
            "status": "no_decision",
            "client_id": client_id,
            "message": "No pending experiments to decide on",
        }
