"""Celery application configuration for background task processing."""

from celery import Celery
from celery.schedules import crontab

from .config import settings

# Create Celery application
celery_app = Celery(
    "reaper",
    broker=settings.redis_url,
    backend=settings.redis_url,
    include=[
        "reaper.workers.sync_worker",
        "reaper.workers.agent_worker",
        "reaper.workers.transform_worker",
    ],
)

# Celery configuration
celery_app.conf.update(
    # Task serialization
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",

    # Timezone
    timezone="UTC",
    enable_utc=True,

    # Task execution
    task_acks_late=True,  # Acknowledge after task completes
    task_reject_on_worker_lost=True,
    task_track_started=True,

    # Result backend
    result_expires=86400,  # Results expire after 24 hours

    # Worker settings
    worker_prefetch_multiplier=1,  # Fair scheduling
    worker_concurrency=4,

    # Task time limits
    task_time_limit=600,  # 10 minute hard limit
    task_soft_time_limit=540,  # 9 minute soft limit (allows cleanup)

    # Retry settings
    task_default_retry_delay=60,  # 1 minute initial delay
    task_max_retries=3,
)

# Beat schedule (periodic tasks)
celery_app.conf.beat_schedule = {
    # Data syncs (5am PST = 13:00 UTC)
    "sync-youtube-daily": {
        "task": "reaper.workers.sync_worker.sync_all_youtube",
        "schedule": crontab(hour=13, minute=0),
    },
    "sync-ga4-daily": {
        "task": "reaper.workers.sync_worker.sync_all_ga4",
        "schedule": crontab(hour=13, minute=15),
    },
    "sync-attio-hourly": {
        "task": "reaper.workers.sync_worker.sync_all_attio",
        "schedule": crontab(minute=0),  # Every hour
    },

    # Transform jobs (5:30am PST = 13:30 UTC)
    "transform-daily": {
        "task": "reaper.workers.transform_worker.run_daily_transforms",
        "schedule": crontab(hour=13, minute=30),
    },

    # Agent cycles (6am PST = 14:00 UTC)
    "strategist-analysis": {
        "task": "reaper.workers.agent_worker.run_marketing_strategist",
        "schedule": crontab(hour=14, minute=0),
    },
    "reaper-synthesis": {
        "task": "reaper.workers.agent_worker.run_reaper_synthesis",
        "schedule": crontab(hour=14, minute=30),
    },

    # Experiment monitoring (every 4 hours)
    "monitor-experiments": {
        "task": "reaper.workers.agent_worker.monitor_experiments",
        "schedule": crontab(minute=0, hour="*/4"),
    },
}
