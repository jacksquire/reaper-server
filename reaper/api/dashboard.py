"""Dashboard API routes."""

from datetime import date
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from reaper.core.database import get_db
from reaper.models import Client, Experiment, DailyDecision

router = APIRouter()


@router.get("/clients")
async def list_clients(
    db: Session = Depends(get_db),
    active_only: bool = True,
):
    """List all clients."""
    query = db.query(Client)
    if active_only:
        query = query.filter(Client.is_active == True)

    clients = query.all()
    return {
        "clients": [
            {
                "id": c.id,
                "name": c.name,
                "industry": c.industry,
                "is_active": c.is_active,
            }
            for c in clients
        ]
    }


@router.get("/clients/{client_id}")
async def get_client(
    client_id: str,
    db: Session = Depends(get_db),
):
    """Get client details."""
    client = db.query(Client).filter(Client.id == client_id).first()
    if not client:
        raise HTTPException(status_code=404, detail="Client not found")

    return {
        "id": client.id,
        "name": client.name,
        "industry": client.industry,
        "website_url": client.website_url,
        "risk_tolerance": client.risk_tolerance.value if client.risk_tolerance else None,
        "strategic_goals": client.strategic_goals,
        "monthly_revenue": client.monthly_revenue,
        "is_active": client.is_active,
    }


@router.get("/clients/{client_id}/experiments")
async def list_experiments(
    client_id: str,
    db: Session = Depends(get_db),
    status: Optional[str] = None,
    limit: int = 20,
):
    """List experiments for a client."""
    query = db.query(Experiment).filter(Experiment.client_id == client_id)

    if status:
        query = query.filter(Experiment.status == status)

    experiments = query.order_by(Experiment.created_at.desc()).limit(limit).all()

    return {
        "experiments": [
            {
                "id": e.id,
                "hypothesis": e.hypothesis,
                "status": e.status.value if e.status else None,
                "result": e.result.value if e.result else None,
                "total_score": e.total_score,
                "lift_percentage": e.lift_percentage,
                "created_at": e.created_at.isoformat() if e.created_at else None,
            }
            for e in experiments
        ]
    }


@router.get("/clients/{client_id}/decisions")
async def list_decisions(
    client_id: str,
    db: Session = Depends(get_db),
    status: Optional[str] = None,
    decision_date: Optional[date] = None,
):
    """List daily decisions for a client."""
    query = db.query(DailyDecision).filter(DailyDecision.client_id == client_id)

    if status:
        query = query.filter(DailyDecision.status == status)
    if decision_date:
        query = query.filter(DailyDecision.decision_date == decision_date)

    decisions = query.order_by(DailyDecision.created_at.desc()).limit(30).all()

    return {
        "decisions": [
            {
                "id": d.id,
                "decision_date": d.decision_date.isoformat(),
                "title": d.title,
                "summary": d.summary,
                "status": d.status.value if d.status else None,
                "priority_score": d.priority_score,
                "risk_level": d.risk_level,
            }
            for d in decisions
        ]
    }


@router.get("/admin/daily-decisions")
async def admin_daily_decisions(
    db: Session = Depends(get_db),
    client_id: Optional[str] = None,
    decision_date: Optional[date] = None,
):
    """Admin view of daily decisions."""
    query = db.query(DailyDecision)

    if client_id:
        query = query.filter(DailyDecision.client_id == client_id)
    if decision_date:
        query = query.filter(DailyDecision.decision_date == decision_date)

    decisions = query.order_by(DailyDecision.created_at.desc()).limit(50).all()

    return {
        "decisions": [
            {
                "id": d.id,
                "client_id": d.client_id,
                "decision_date": d.decision_date.isoformat(),
                "title": d.title,
                "status": d.status.value if d.status else None,
                "email_sent_at": d.email_sent_at.isoformat() if d.email_sent_at else None,
                "responded_at": d.responded_at.isoformat() if d.responded_at else None,
            }
            for d in decisions
        ]
    }
