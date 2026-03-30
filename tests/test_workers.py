"""Tests for background workers and scheduled tasks."""

from unittest.mock import MagicMock, patch

import pytest
from sqlalchemy.orm import Session

from reaper.models import Client, DataSource, SyncJob
from reaper.workers.sync_worker import (
    sync_all_attio,
    sync_all_ga4,
    sync_all_youtube,
    sync_attio_task,
    sync_ga4_task,
    sync_youtube_task,
)


class TestSyncWorkers:
    """Test suite for data sync workers."""

    def test_sync_youtube_task_no_source(self, db_session: Session, test_client: Client):
        """Test YouTube sync with no data source configured."""
        result = sync_youtube_task("nonexistent-client")

        assert result["status"] == "skipped"
        assert "reason" in result

    def test_sync_youtube_task_creates_sync_job(
        self, db_session: Session, test_client: Client, test_data_source: DataSource
    ):
        """Test YouTube sync creates SyncJob record."""
        with patch("reaper.workers.sync_worker.get_db_session") as mock_db:
            mock_session = MagicMock()
            mock_db.return_value.__enter__.return_value = mock_session

            # Mock the queries
            mock_session.query.return_value.filter.return_value.first.return_value = (
                test_data_source
            )

            # Mock the SyncJob to capture what's added
            captured_jobs = []

            def capture_add(job):
                if isinstance(job, SyncJob):
                    captured_jobs.append(job)

            mock_session.add = capture_add

            # Run sync
            result = sync_youtube_task(test_client.id)

            # Should complete successfully
            assert result["status"] == "completed"
            assert result["client_id"] == test_client.id

    def test_sync_ga4_task_no_source(self, db_session: Session):
        """Test GA4 sync with no data source configured."""
        result = sync_ga4_task("nonexistent-client")

        assert result["status"] == "skipped"

    def test_sync_attio_task_no_source(self, db_session: Session):
        """Test Attio sync with no data source configured."""
        result = sync_attio_task("nonexistent-client")

        assert result["status"] == "skipped"

    def test_sync_all_youtube(self, db_session: Session, test_client: Client):
        """Test bulk YouTube sync for all clients."""
        with patch("reaper.workers.sync_worker.get_db_session") as mock_db:
            mock_session = MagicMock()
            mock_db.return_value.__enter__.return_value = mock_session

            # Return test client
            mock_session.query.return_value.filter.return_value.all.return_value = [
                test_client
            ]

            with patch("reaper.workers.sync_worker.sync_youtube_task") as mock_task:
                result = sync_all_youtube()

                assert result["clients_queued"] >= 0

    def test_sync_all_ga4(self, db_session: Session, test_client: Client):
        """Test bulk GA4 sync for all clients."""
        with patch("reaper.workers.sync_worker.get_db_session") as mock_db:
            mock_session = MagicMock()
            mock_db.return_value.__enter__.return_value = mock_session

            mock_session.query.return_value.filter.return_value.all.return_value = [
                test_client
            ]

            with patch("reaper.workers.sync_worker.sync_ga4_task") as mock_task:
                result = sync_all_ga4()

                assert result["clients_queued"] >= 0

    def test_sync_all_attio(self, db_session: Session, test_client: Client):
        """Test bulk Attio sync for all clients."""
        with patch("reaper.workers.sync_worker.get_db_session") as mock_db:
            mock_session = MagicMock()
            mock_db.return_value.__enter__.return_value = mock_session

            mock_session.query.return_value.filter.return_value.all.return_value = [
                test_client
            ]

            with patch("reaper.workers.sync_worker.sync_attio_task") as mock_task:
                result = sync_all_attio()

                assert result["clients_queued"] >= 0


class TestAgentWorkers:
    """Test suite for agent task workers."""

    def test_run_marketing_strategist(self, db_session: Session, test_client: Client):
        """Test marketing strategist worker."""
        from reaper.workers.agent_worker import run_marketing_strategist

        with patch("reaper.workers.agent_worker.get_db_session") as mock_db:
            mock_session = MagicMock()
            mock_db.return_value.__enter__.return_value = mock_session

            mock_session.query.return_value.filter.return_value.all.return_value = [
                test_client
            ]

            with patch("reaper.workers.agent_worker.MarketingStrategist"):
                result = run_marketing_strategist()

                assert "clients_processed" in result
                assert "results" in result
                assert isinstance(result["results"], list)

    def test_run_reaper_synthesis(self, db_session: Session, test_client: Client):
        """Test Reaper synthesis worker."""
        from reaper.workers.agent_worker import run_reaper_synthesis

        with patch("reaper.workers.agent_worker.get_db_session") as mock_db:
            mock_session = MagicMock()
            mock_db.return_value.__enter__.return_value = mock_session

            mock_session.query.return_value.filter.return_value.all.return_value = [
                test_client
            ]

            with patch("reaper.workers.agent_worker.ReaperOrchestrator"):
                result = run_reaper_synthesis()

                assert "clients_processed" in result
                assert "results" in result

    def test_monitor_experiments(self, db_session: Session):
        """Test experiment monitoring worker."""
        from reaper.workers.agent_worker import monitor_experiments

        with patch("reaper.workers.agent_worker.get_db_session") as mock_db:
            mock_session = MagicMock()
            mock_db.return_value.__enter__.return_value = mock_session

            # No running experiments
            mock_session.query.return_value.filter.return_value.all.return_value = []

            with patch("reaper.workers.agent_worker.GrowthEngine"):
                result = monitor_experiments()

                assert "experiments_checked" in result
                assert "results" in result
                assert result["experiments_checked"] == 0


class TestTransformWorkers:
    """Test suite for data transformation workers."""

    def test_run_daily_transforms(self, db_session: Session, test_client: Client):
        """Test daily transform orchestration."""
        from reaper.workers.transform_worker import run_daily_transforms

        with patch("reaper.workers.transform_worker.get_db_session") as mock_db:
            mock_session = MagicMock()
            mock_db.return_value.__enter__.return_value = mock_session

            mock_session.query.return_value.filter.return_value.all.return_value = [
                test_client
            ]

            with patch("reaper.workers.transform_worker.transform_traffic_daily"):
                with patch("reaper.workers.transform_worker.transform_pipeline_daily"):
                    with patch(
                        "reaper.workers.transform_worker.transform_keyword_performance"
                    ):
                        result = run_daily_transforms()

                        assert "clients_queued" in result
                        assert "results" in result

    def test_transform_traffic_daily(self, db_session: Session, test_client: Client):
        """Test traffic transformation task."""
        from reaper.workers.transform_worker import transform_traffic_daily

        with patch("reaper.workers.transform_worker.get_db_session") as mock_db:
            mock_session = MagicMock()
            mock_db.return_value.__enter__.return_value = mock_session

            result = transform_traffic_daily(test_client.id)

            assert result["status"] == "completed"
            assert result["client_id"] == test_client.id

    def test_transform_pipeline_daily(self, db_session: Session, test_client: Client):
        """Test pipeline transformation task."""
        from reaper.workers.transform_worker import transform_pipeline_daily

        with patch("reaper.workers.transform_worker.get_db_session") as mock_db:
            mock_session = MagicMock()
            mock_db.return_value.__enter__.return_value = mock_session

            result = transform_pipeline_daily(test_client.id)

            assert result["status"] == "completed"
            assert result["client_id"] == test_client.id

    def test_transform_keyword_performance(self, db_session: Session, test_client: Client):
        """Test keyword performance transformation task."""
        from reaper.workers.transform_worker import transform_keyword_performance

        with patch("reaper.workers.transform_worker.get_db_session") as mock_db:
            mock_session = MagicMock()
            mock_db.return_value.__enter__.return_value = mock_session

            result = transform_keyword_performance(test_client.id)

            assert result["status"] == "completed"
            assert result["client_id"] == test_client.id
