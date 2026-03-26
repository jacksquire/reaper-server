"""Agent task workers."""

import asyncio

from celery import shared_task

from reaper.core.database import get_db_session
from reaper.models import Client


@shared_task
def run_marketing_strategist():
    """
    Run marketing strategist analysis for all active clients.

    Scheduled daily at 6am PST (14:00 UTC).
    """
    from reaper.agents.marketing_strategist import MarketingStrategist

    strategist = MarketingStrategist()

    with get_db_session() as db:
        clients = db.query(Client).filter(Client.is_active == True).all()

    results = []
    for client in clients:
        try:
            hypotheses = asyncio.run(strategist.analyze_client(client.id))
            results.append({
                "client_id": client.id,
                "hypotheses_generated": len(hypotheses),
                "status": "success",
            })
        except Exception as e:
            results.append({
                "client_id": client.id,
                "error": str(e),
                "status": "failed",
            })

    return {"clients_processed": len(clients), "results": results}


@shared_task
def run_reaper_synthesis():
    """
    Run Reaper daily synthesis for all active clients.

    Scheduled daily at 6:30am PST (14:30 UTC).
    """
    from reaper.agents.orchestrator import ReaperOrchestrator

    orchestrator = ReaperOrchestrator()

    with get_db_session() as db:
        clients = db.query(Client).filter(Client.is_active == True).all()

    results = []
    for client in clients:
        try:
            decision = asyncio.run(orchestrator.run_daily_cycle(client.id))
            results.append({
                "client_id": client.id,
                "decision_created": decision is not None,
                "decision_id": decision.id if decision else None,
                "status": "success",
            })
        except Exception as e:
            results.append({
                "client_id": client.id,
                "error": str(e),
                "status": "failed",
            })

    return {"clients_processed": len(clients), "results": results}


@shared_task
def monitor_experiments():
    """
    Monitor running experiments for guardrail violations.

    Scheduled every 4 hours.
    """
    from reaper.agents.growth_engine import GrowthEngine
    from reaper.models import Experiment

    engine = GrowthEngine()

    with get_db_session() as db:
        running = db.query(Experiment).filter(
            Experiment.status == "running"
        ).all()

    results = []
    for exp in running:
        try:
            # Check guardrails
            should_continue = asyncio.run(engine.check_guardrails(exp.id))

            # Check if sample size reached
            if should_continue and exp.current_sample_size >= (exp.required_sample_size or 0):
                asyncio.run(engine.conclude_experiment(exp.id))
                results.append({
                    "experiment_id": exp.id,
                    "action": "concluded",
                })
            elif not should_continue:
                results.append({
                    "experiment_id": exp.id,
                    "action": "guardrail_violated",
                })
            else:
                results.append({
                    "experiment_id": exp.id,
                    "action": "continue",
                })
        except Exception as e:
            results.append({
                "experiment_id": exp.id,
                "error": str(e),
            })

    return {"experiments_checked": len(running), "results": results}


@shared_task
def deploy_approved_experiment(experiment_id: int):
    """
    Deploy a newly approved experiment.

    Triggered via event when experiment is approved.
    """
    from reaper.agents.growth_engine import GrowthEngine

    engine = GrowthEngine()
    success = asyncio.run(engine.deploy_experiment(experiment_id))

    return {
        "experiment_id": experiment_id,
        "deployed": success,
    }
