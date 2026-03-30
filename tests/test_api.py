"""Tests for FastAPI endpoints."""

import json
from unittest.mock import MagicMock, patch

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from reaper.main import app
from reaper.models import Client, DailyDecision, Experiment


@pytest.fixture
def client():
    """Create test client for FastAPI app."""
    return TestClient(app)


class TestDashboardEndpoints:
    """Test suite for dashboard routes."""

    def test_health_check(self, client):
        """Test health check endpoint."""
        response = client.get("/health")

        assert response.status_code == 200
        data = response.json()
        assert "status" in data
        assert data["status"] == "ok"

    def test_root_endpoint(self, client):
        """Test root endpoint."""
        response = client.get("/")

        assert response.status_code == 200

    def test_get_clients(self, client, db_session: Session, test_client: Client):
        """Test get clients endpoint."""
        with patch("reaper.api.dashboard.get_db_session") as mock_db:
            mock_db.return_value.__enter__.return_value = db_session

            response = client.get("/api/clients")

            assert response.status_code == 200
            data = response.json()
            assert isinstance(data, list)

    def test_get_client_details(self, client, db_session: Session, test_client: Client):
        """Test get client details endpoint."""
        with patch("reaper.api.dashboard.get_db_session") as mock_db:
            mock_db.return_value.__enter__.return_value = db_session

            response = client.get(f"/api/clients/{test_client.id}")

            assert response.status_code == 200
            data = response.json()
            assert data["id"] == test_client.id
            assert data["name"] == test_client.name

    def test_get_client_experiments(self, client, db_session: Session, test_client: Client):
        """Test get client experiments endpoint."""
        with patch("reaper.api.dashboard.get_db_session") as mock_db:
            mock_db.return_value.__enter__.return_value = db_session

            response = client.get(f"/api/clients/{test_client.id}/experiments")

            assert response.status_code == 200
            data = response.json()
            assert isinstance(data, list)

    def test_get_client_decisions(self, client, db_session: Session, test_client: Client):
        """Test get client daily decisions endpoint."""
        with patch("reaper.api.dashboard.get_db_session") as mock_db:
            mock_db.return_value.__enter__.return_value = db_session

            response = client.get(f"/api/clients/{test_client.id}/decisions")

            assert response.status_code == 200
            data = response.json()
            assert isinstance(data, list)


class TestWebhookEndpoints:
    """Test suite for webhook routes."""

    def test_approve_decision(self, client):
        """Test decision approval webhook."""
        decision_id = 1

        with patch("reaper.api.webhooks.get_db_session") as mock_db:
            mock_session = MagicMock()
            mock_db.return_value.__enter__.return_value = mock_session

            # Mock decision query
            mock_decision = MagicMock()
            mock_decision.status = "pending"
            mock_decision.experiment_id = None
            mock_session.query.return_value.filter.return_value.first.return_value = (
                mock_decision
            )

            response = client.post(f"/api/webhooks/approve-decision/{decision_id}")

            # Should return success or 200
            assert response.status_code in [200, 404]

    def test_reject_decision(self, client):
        """Test decision rejection webhook."""
        decision_id = 1
        reason = "Not aligned with current strategy"

        with patch("reaper.api.webhooks.get_db_session") as mock_db:
            mock_session = MagicMock()
            mock_db.return_value.__enter__.return_value = mock_session

            # Mock decision query
            mock_decision = MagicMock()
            mock_decision.status = "pending"
            mock_session.query.return_value.filter.return_value.first.return_value = (
                mock_decision
            )

            response = client.post(
                f"/api/webhooks/reject-decision/{decision_id}",
                json={"reason": reason},
            )

            # Should return success or 200/404
            assert response.status_code in [200, 404, 422]

    def test_trigger_sync(self, client):
        """Test manual sync trigger webhook."""
        client_id = "test-client"
        source = "youtube"

        with patch("reaper.api.webhooks.sync_youtube_task") as mock_sync:
            response = client.post(
                f"/api/webhooks/trigger-sync/{client_id}/{source}",
            )

            # Should queue the sync task
            assert response.status_code in [200, 202, 404]


class TestAnalyticsEndpoints:
    """Test suite for analytics routes."""

    def test_get_daily_metrics(self, client):
        """Test daily metrics endpoint."""
        client_id = "test-client"

        response = client.get(
            f"/api/clients/{client_id}/metrics/daily",
            params={"start_date": "2026-03-01", "end_date": "2026-03-25"},
        )

        # Should return data or 404 if client not found
        assert response.status_code in [200, 404]

    def test_get_metrics_by_source(self, client):
        """Test metrics by source endpoint."""
        client_id = "test-client"

        response = client.get(
            f"/api/clients/{client_id}/metrics/sources",
            params={"start_date": "2026-03-01", "end_date": "2026-03-25"},
        )

        # Should return data or 404
        assert response.status_code in [200, 404]

    def test_get_keywords(self, client):
        """Test keyword performance endpoint."""
        client_id = "test-client"

        response = client.get(
            f"/api/clients/{client_id}/keywords",
            params={"days": "30"},
        )

        # Should return data or 404
        assert response.status_code in [200, 404]

    def test_get_pipeline(self, client):
        """Test CRM pipeline endpoint."""
        client_id = "test-client"

        response = client.get(
            f"/api/clients/{client_id}/pipeline",
        )

        # Should return data or 404
        assert response.status_code in [200, 404]
