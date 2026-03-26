"""Data sync workers for external data sources."""

from datetime import datetime

from celery import shared_task

from reaper.core.database import get_db_session
from reaper.models import Client, DataSource, SyncJob


@shared_task(bind=True, max_retries=3)
def sync_youtube_task(self, client_id: str, data_source_id: int | None = None):
    """
    Sync YouTube videos and transcripts for a client.
    """
    from reaper.integrations.youtube import YouTubeIntegration

    with get_db_session() as db:
        # Get data source
        query = db.query(DataSource).filter(
            DataSource.client_id == client_id,
            DataSource.source_type == "youtube",
            DataSource.is_enabled == True,
        )
        if data_source_id:
            query = query.filter(DataSource.id == data_source_id)

        data_source = query.first()
        if not data_source:
            return {"status": "skipped", "reason": "No YouTube data source configured"}

        # Create sync job
        job = SyncJob(
            data_source_id=data_source.id,
            client_id=client_id,
            status="running",
            started_at=datetime.utcnow(),
        )
        db.add(job)
        db.commit()

        try:
            # TODO: Implement actual YouTube sync
            # youtube = YouTubeIntegration()
            # videos = youtube.fetch_channel_videos(data_source.external_id)
            # for video in videos:
            #     transcript = youtube.fetch_transcript(video['id'])
            #     ...

            job.status = "completed"
            job.completed_at = datetime.utcnow()
            job.records_processed = 0  # Update with actual count
            data_source.last_synced_at = datetime.utcnow()
            db.commit()

            return {
                "status": "completed",
                "client_id": client_id,
                "records_processed": job.records_processed,
            }

        except Exception as e:
            job.status = "failed"
            job.error_message = str(e)
            job.retry_count = self.request.retries
            db.commit()

            raise self.retry(exc=e, countdown=60 * (2 ** self.request.retries))


@shared_task(bind=True, max_retries=3)
def sync_ga4_task(self, client_id: str, data_source_id: int | None = None):
    """
    Sync Google Analytics 4 data for a client.
    """
    with get_db_session() as db:
        query = db.query(DataSource).filter(
            DataSource.client_id == client_id,
            DataSource.source_type == "ga4",
            DataSource.is_enabled == True,
        )
        if data_source_id:
            query = query.filter(DataSource.id == data_source_id)

        data_source = query.first()
        if not data_source:
            return {"status": "skipped", "reason": "No GA4 data source configured"}

        job = SyncJob(
            data_source_id=data_source.id,
            client_id=client_id,
            status="running",
            started_at=datetime.utcnow(),
        )
        db.add(job)
        db.commit()

        try:
            # TODO: Implement actual GA4 sync
            job.status = "completed"
            job.completed_at = datetime.utcnow()
            data_source.last_synced_at = datetime.utcnow()
            db.commit()

            return {"status": "completed", "client_id": client_id}

        except Exception as e:
            job.status = "failed"
            job.error_message = str(e)
            db.commit()
            raise self.retry(exc=e, countdown=60 * (2 ** self.request.retries))


@shared_task(bind=True, max_retries=3)
def sync_attio_task(self, client_id: str, data_source_id: int | None = None):
    """
    Sync Attio CRM data for a client.
    """
    with get_db_session() as db:
        query = db.query(DataSource).filter(
            DataSource.client_id == client_id,
            DataSource.source_type == "attio",
            DataSource.is_enabled == True,
        )
        if data_source_id:
            query = query.filter(DataSource.id == data_source_id)

        data_source = query.first()
        if not data_source:
            return {"status": "skipped", "reason": "No Attio data source configured"}

        job = SyncJob(
            data_source_id=data_source.id,
            client_id=client_id,
            status="running",
            started_at=datetime.utcnow(),
        )
        db.add(job)
        db.commit()

        try:
            # TODO: Implement actual Attio sync
            job.status = "completed"
            job.completed_at = datetime.utcnow()
            data_source.last_synced_at = datetime.utcnow()
            db.commit()

            return {"status": "completed", "client_id": client_id}

        except Exception as e:
            job.status = "failed"
            job.error_message = str(e)
            db.commit()
            raise self.retry(exc=e, countdown=60 * (2 ** self.request.retries))


@shared_task
def sync_all_youtube():
    """Sync YouTube for all active clients."""
    with get_db_session() as db:
        clients = db.query(Client).filter(Client.is_active == True).all()

    for client in clients:
        sync_youtube_task.delay(client.id)

    return {"clients_queued": len(clients)}


@shared_task
def sync_all_ga4():
    """Sync GA4 for all active clients."""
    with get_db_session() as db:
        clients = db.query(Client).filter(Client.is_active == True).all()

    for client in clients:
        sync_ga4_task.delay(client.id)

    return {"clients_queued": len(clients)}


@shared_task
def sync_all_attio():
    """Sync Attio for all active clients."""
    with get_db_session() as db:
        clients = db.query(Client).filter(Client.is_active == True).all()

    for client in clients:
        sync_attio_task.delay(client.id)

    return {"clients_queued": len(clients)}
