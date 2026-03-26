"""Analytics API for data warehouse queries."""

from datetime import date, timedelta
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func
from sqlalchemy.orm import Session

from reaper.core.database import get_db
from reaper.models import (
    Client,
    FactTrafficDaily,
    FactKeywordPerformance,
    FactPipelineDaily,
)

router = APIRouter()


@router.get("/{client_id}/metrics/daily")
async def get_daily_metrics(
    client_id: str,
    db: Session = Depends(get_db),
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
):
    """
    Get daily traffic and conversion metrics.

    Defaults to last 30 days if no dates specified.
    """
    # Verify client exists
    client = db.query(Client).filter(Client.id == client_id).first()
    if not client:
        raise HTTPException(status_code=404, detail="Client not found")

    # Default date range
    if not end_date:
        end_date = date.today()
    if not start_date:
        start_date = end_date - timedelta(days=30)

    # Query metrics
    metrics = (
        db.query(FactTrafficDaily)
        .filter(
            FactTrafficDaily.client_id == client_id,
            FactTrafficDaily.fact_date >= start_date,
            FactTrafficDaily.fact_date <= end_date,
        )
        .order_by(FactTrafficDaily.fact_date)
        .all()
    )

    # Aggregate by date
    by_date = {}
    for m in metrics:
        d = m.fact_date.isoformat()
        if d not in by_date:
            by_date[d] = {
                "date": d,
                "sessions": 0,
                "users": 0,
                "conversions": 0,
                "revenue": 0.0,
            }
        by_date[d]["sessions"] += m.sessions
        by_date[d]["users"] += m.users
        by_date[d]["conversions"] += m.conversions
        by_date[d]["revenue"] += m.revenue or 0

    # Calculate totals
    total_sessions = sum(d["sessions"] for d in by_date.values())
    total_conversions = sum(d["conversions"] for d in by_date.values())
    total_revenue = sum(d["revenue"] for d in by_date.values())

    return {
        "client_id": client_id,
        "start_date": start_date.isoformat(),
        "end_date": end_date.isoformat(),
        "summary": {
            "total_sessions": total_sessions,
            "total_conversions": total_conversions,
            "conversion_rate": (
                total_conversions / total_sessions * 100
                if total_sessions > 0 else 0
            ),
            "total_revenue": total_revenue,
        },
        "daily": list(by_date.values()),
    }


@router.get("/{client_id}/metrics/sources")
async def get_source_metrics(
    client_id: str,
    db: Session = Depends(get_db),
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
):
    """
    Get metrics broken down by traffic source.
    """
    if not end_date:
        end_date = date.today()
    if not start_date:
        start_date = end_date - timedelta(days=30)

    # Query aggregated by source
    results = (
        db.query(
            FactTrafficDaily.source,
            FactTrafficDaily.medium,
            func.sum(FactTrafficDaily.sessions).label("sessions"),
            func.sum(FactTrafficDaily.conversions).label("conversions"),
            func.sum(FactTrafficDaily.revenue).label("revenue"),
        )
        .filter(
            FactTrafficDaily.client_id == client_id,
            FactTrafficDaily.fact_date >= start_date,
            FactTrafficDaily.fact_date <= end_date,
        )
        .group_by(FactTrafficDaily.source, FactTrafficDaily.medium)
        .order_by(func.sum(FactTrafficDaily.sessions).desc())
        .all()
    )

    sources = [
        {
            "source": r.source or "direct",
            "medium": r.medium or "none",
            "sessions": int(r.sessions or 0),
            "conversions": int(r.conversions or 0),
            "conversion_rate": (
                (r.conversions or 0) / (r.sessions or 1) * 100
            ),
            "revenue": float(r.revenue or 0),
        }
        for r in results
    ]

    return {
        "client_id": client_id,
        "start_date": start_date.isoformat(),
        "end_date": end_date.isoformat(),
        "sources": sources,
    }


@router.get("/{client_id}/keywords")
async def get_keyword_performance(
    client_id: str,
    db: Session = Depends(get_db),
    limit: int = 50,
):
    """
    Get top keyword performance.
    """
    # Get latest date with data
    latest_date = (
        db.query(func.max(FactKeywordPerformance.fact_date))
        .filter(FactKeywordPerformance.client_id == client_id)
        .scalar()
    )

    if not latest_date:
        return {"client_id": client_id, "keywords": []}

    keywords = (
        db.query(FactKeywordPerformance)
        .filter(
            FactKeywordPerformance.client_id == client_id,
            FactKeywordPerformance.fact_date == latest_date,
        )
        .order_by(FactKeywordPerformance.clicks.desc())
        .limit(limit)
        .all()
    )

    return {
        "client_id": client_id,
        "as_of": latest_date.isoformat(),
        "keywords": [
            {
                "keyword": k.keyword,
                "position": k.position,
                "position_change_7d": k.position_change_7d,
                "clicks": k.clicks,
                "impressions": k.impressions,
                "ctr": k.ctr,
                "search_volume": k.search_volume,
                "estimated_value": k.estimated_value,
            }
            for k in keywords
        ],
    }


@router.get("/{client_id}/pipeline")
async def get_pipeline_metrics(
    client_id: str,
    db: Session = Depends(get_db),
):
    """
    Get CRM pipeline metrics by stage.
    """
    # Get latest date with data
    latest_date = (
        db.query(func.max(FactPipelineDaily.fact_date))
        .filter(FactPipelineDaily.client_id == client_id)
        .scalar()
    )

    if not latest_date:
        return {"client_id": client_id, "stages": []}

    stages = (
        db.query(FactPipelineDaily)
        .filter(
            FactPipelineDaily.client_id == client_id,
            FactPipelineDaily.fact_date == latest_date,
        )
        .all()
    )

    total_value = sum(s.total_value for s in stages)
    total_deals = sum(s.deal_count for s in stages)

    return {
        "client_id": client_id,
        "as_of": latest_date.isoformat(),
        "summary": {
            "total_pipeline_value": total_value,
            "total_deals": total_deals,
            "weighted_value": sum(s.weighted_value for s in stages),
        },
        "stages": [
            {
                "stage": s.stage,
                "deal_count": s.deal_count,
                "deal_count_change_7d": s.deal_count_change_7d,
                "total_value": s.total_value,
                "weighted_value": s.weighted_value,
                "conversion_rate": s.stage_conversion_rate,
                "avg_days_in_stage": s.avg_days_in_stage,
            }
            for s in stages
        ],
    }
