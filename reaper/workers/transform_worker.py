"""Data transformation workers (dbt-style SQL transforms)."""

from datetime import date, timedelta

from celery import shared_task
from sqlalchemy import text

from reaper.core.database import get_db_session
from reaper.models import Client


@shared_task
def run_daily_transforms():
    """
    Run all daily transformation jobs.

    Scheduled at 5:30am PST (13:30 UTC).
    """
    with get_db_session() as db:
        clients = db.query(Client).filter(Client.is_active == True).all()

    results = []
    for client in clients:
        try:
            transform_traffic_daily.delay(client.id)
            transform_pipeline_daily.delay(client.id)
            transform_keyword_performance.delay(client.id)
            results.append({"client_id": client.id, "status": "queued"})
        except Exception as e:
            results.append({"client_id": client.id, "error": str(e)})

    return {"clients_queued": len(clients), "results": results}


@shared_task
def transform_traffic_daily(client_id: str, target_date: date | None = None):
    """
    Transform raw GA4 events into fact_traffic_daily.

    Aggregates by source, medium, landing page.
    Calculates week-over-week changes.
    """
    if target_date is None:
        target_date = date.today() - timedelta(days=1)

    with get_db_session() as db:
        # Delete existing records for this date
        db.execute(
            text("""
                DELETE FROM fact_traffic_daily
                WHERE client_id = :client_id AND fact_date = :target_date
            """),
            {"client_id": client_id, "target_date": target_date},
        )

        # Insert aggregated data
        db.execute(
            text("""
                INSERT INTO fact_traffic_daily (
                    client_id, fact_date, source, medium, landing_page,
                    sessions, users, new_users, page_views,
                    bounce_rate, avg_session_duration,
                    conversions, conversion_rate, revenue,
                    created_at
                )
                SELECT
                    client_id,
                    event_date,
                    source,
                    medium,
                    landing_page,
                    SUM(sessions),
                    SUM(users),
                    SUM(new_users),
                    SUM(page_views),
                    AVG(bounce_rate),
                    AVG(avg_session_duration),
                    SUM(conversions),
                    CASE WHEN SUM(sessions) > 0
                        THEN SUM(conversions)::float / SUM(sessions) * 100
                        ELSE 0
                    END,
                    SUM(revenue),
                    NOW()
                FROM raw_ga4_events
                WHERE client_id = :client_id AND event_date = :target_date
                GROUP BY client_id, event_date, source, medium, landing_page
            """),
            {"client_id": client_id, "target_date": target_date},
        )

        # Calculate week-over-week changes
        week_ago = target_date - timedelta(days=7)
        db.execute(
            text("""
                UPDATE fact_traffic_daily f
                SET
                    sessions_wow_change = CASE
                        WHEN p.sessions > 0
                        THEN (f.sessions - p.sessions)::float / p.sessions * 100
                        ELSE NULL
                    END,
                    conversions_wow_change = CASE
                        WHEN p.conversions > 0
                        THEN (f.conversions - p.conversions)::float / p.conversions * 100
                        ELSE NULL
                    END
                FROM fact_traffic_daily p
                WHERE f.client_id = :client_id
                    AND f.fact_date = :target_date
                    AND p.client_id = f.client_id
                    AND p.fact_date = :week_ago
                    AND p.source = f.source
                    AND p.medium = f.medium
                    AND COALESCE(p.landing_page, '') = COALESCE(f.landing_page, '')
            """),
            {"client_id": client_id, "target_date": target_date, "week_ago": week_ago},
        )

        db.commit()

    return {
        "client_id": client_id,
        "target_date": target_date.isoformat(),
        "status": "completed",
    }


@shared_task
def transform_pipeline_daily(client_id: str, target_date: date | None = None):
    """
    Transform raw CRM deals into fact_pipeline_daily.

    Aggregates by stage with deal counts and values.
    """
    if target_date is None:
        target_date = date.today()

    with get_db_session() as db:
        # Delete existing records for this date
        db.execute(
            text("""
                DELETE FROM fact_pipeline_daily
                WHERE client_id = :client_id AND fact_date = :target_date
            """),
            {"client_id": client_id, "target_date": target_date},
        )

        # Insert aggregated data
        db.execute(
            text("""
                INSERT INTO fact_pipeline_daily (
                    client_id, fact_date, stage,
                    deal_count, total_value, weighted_value,
                    created_at
                )
                SELECT
                    client_id,
                    :target_date,
                    stage,
                    COUNT(*),
                    COALESCE(SUM(value), 0),
                    COALESCE(SUM(value * COALESCE(probability, 0.5)), 0),
                    NOW()
                FROM raw_crm_deals
                WHERE client_id = :client_id
                    AND (is_won IS NULL OR is_won = false)
                    AND (is_lost IS NULL OR is_lost = false)
                GROUP BY client_id, stage
            """),
            {"client_id": client_id, "target_date": target_date},
        )

        db.commit()

    return {
        "client_id": client_id,
        "target_date": target_date.isoformat(),
        "status": "completed",
    }


@shared_task
def transform_keyword_performance(client_id: str, target_date: date | None = None):
    """
    Transform raw SERP and GSC data into fact_keyword_performance.

    Merges ranking data with click/impression data.
    """
    if target_date is None:
        target_date = date.today() - timedelta(days=1)

    with get_db_session() as db:
        # Delete existing records for this date
        db.execute(
            text("""
                DELETE FROM fact_keyword_performance
                WHERE client_id = :client_id AND fact_date = :target_date
            """),
            {"client_id": client_id, "target_date": target_date},
        )

        # Insert merged data
        db.execute(
            text("""
                INSERT INTO fact_keyword_performance (
                    client_id, fact_date, keyword, target_url,
                    position, clicks, impressions, ctr,
                    search_volume, created_at
                )
                SELECT
                    COALESCE(s.client_id, g.client_id),
                    :target_date,
                    COALESCE(s.keyword, g.query),
                    COALESCE(s.url, g.page),
                    s.position,
                    COALESCE(SUM(g.clicks), 0),
                    COALESCE(SUM(g.impressions), 0),
                    CASE WHEN SUM(g.impressions) > 0
                        THEN SUM(g.clicks)::float / SUM(g.impressions) * 100
                        ELSE NULL
                    END,
                    s.search_volume,
                    NOW()
                FROM raw_serp_data s
                FULL OUTER JOIN raw_gsc_queries g
                    ON s.client_id = g.client_id
                    AND LOWER(s.keyword) = LOWER(g.query)
                    AND s.check_date = g.query_date
                WHERE (s.client_id = :client_id OR g.client_id = :client_id)
                    AND (s.check_date = :target_date OR g.query_date = :target_date)
                GROUP BY
                    COALESCE(s.client_id, g.client_id),
                    COALESCE(s.keyword, g.query),
                    COALESCE(s.url, g.page),
                    s.position,
                    s.search_volume
            """),
            {"client_id": client_id, "target_date": target_date},
        )

        # Calculate position changes
        week_ago = target_date - timedelta(days=7)
        month_ago = target_date - timedelta(days=30)

        db.execute(
            text("""
                UPDATE fact_keyword_performance f
                SET
                    position_change_7d = p7.position - f.position,
                    position_change_30d = p30.position - f.position
                FROM
                    fact_keyword_performance p7,
                    fact_keyword_performance p30
                WHERE f.client_id = :client_id
                    AND f.fact_date = :target_date
                    AND p7.client_id = f.client_id
                    AND p7.keyword = f.keyword
                    AND p7.fact_date = :week_ago
                    AND p30.client_id = f.client_id
                    AND p30.keyword = f.keyword
                    AND p30.fact_date = :month_ago
            """),
            {
                "client_id": client_id,
                "target_date": target_date,
                "week_ago": week_ago,
                "month_ago": month_ago,
            },
        )

        db.commit()

    return {
        "client_id": client_id,
        "target_date": target_date.isoformat(),
        "status": "completed",
    }
