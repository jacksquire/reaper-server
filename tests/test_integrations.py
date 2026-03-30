"""Tests for external service integrations."""

from datetime import date, timedelta

import pytest

from reaper.integrations.attio_crm import AttioIntegration
from reaper.integrations.ga4 import GA4Integration
from reaper.integrations.youtube import YouTubeIntegration


class TestYouTubeIntegration:
    """Test suite for YouTube integration."""

    def test_initialization(self):
        """Test YouTube integration initialization."""
        yt = YouTubeIntegration()

        assert yt is not None
        assert yt.BASE_URL == "https://www.googleapis.com/youtube/v3"

    def test_fetch_channel_videos_returns_list(self):
        """Test that fetch_channel_videos returns a list."""
        yt = YouTubeIntegration()

        # Should return empty list (stub implementation)
        result = yt.fetch_channel_videos("UCxxxxxx")

        assert isinstance(result, list)

    def test_fetch_transcript_returns_none(self):
        """Test that fetch_transcript returns None (stub)."""
        yt = YouTubeIntegration()

        result = yt.fetch_transcript("video123")

        assert result is None

    def test_fetch_video_stats_returns_none(self):
        """Test that fetch_video_stats returns None (stub)."""
        yt = YouTubeIntegration()

        result = yt.fetch_video_stats("video123")

        assert result is None


class TestGA4Integration:
    """Test suite for GA4 integration."""

    def test_initialization(self):
        """Test GA4 integration initialization."""
        ga4 = GA4Integration()

        assert ga4 is not None
        assert ga4.BASE_URL == "https://analyticsdata.googleapis.com/v1beta"

    def test_fetch_daily_metrics_returns_list(self):
        """Test that fetch_daily_metrics returns a list."""
        ga4 = GA4Integration()

        result = ga4.fetch_daily_metrics(
            property_id="123456",
            start_date=date.today() - timedelta(days=30),
            end_date=date.today(),
        )

        assert isinstance(result, list)

    def test_fetch_page_metrics_returns_list(self):
        """Test that fetch_page_metrics returns a list."""
        ga4 = GA4Integration()

        result = ga4.fetch_page_metrics(
            property_id="123456",
            start_date=date.today() - timedelta(days=30),
            end_date=date.today(),
        )

        assert isinstance(result, list)

    def test_get_conversion_rate_returns_float(self):
        """Test that get_conversion_rate returns a float."""
        ga4 = GA4Integration()

        result = ga4.get_conversion_rate(property_id="123456")

        assert isinstance(result, float)
        assert result >= 0


class TestAttioIntegration:
    """Test suite for Attio CRM integration."""

    def test_initialization(self):
        """Test Attio integration initialization."""
        attio = AttioIntegration(api_key="test-key-123")

        assert attio is not None
        assert attio.BASE_URL == "https://api.attio.com/v2"
        assert attio.api_key == "test-key-123"

    def test_fetch_contacts_returns_list(self):
        """Test that fetch_contacts returns a list."""
        attio = AttioIntegration(api_key="test-key")

        result = attio.fetch_contacts(limit=100)

        assert isinstance(result, list)

    def test_fetch_deals_returns_list(self):
        """Test that fetch_deals returns a list."""
        attio = AttioIntegration(api_key="test-key")

        result = attio.fetch_deals(limit=100)

        assert isinstance(result, list)

    def test_fetch_companies_returns_list(self):
        """Test that fetch_companies returns a list."""
        attio = AttioIntegration(api_key="test-key")

        result = attio.fetch_companies(limit=100)

        assert isinstance(result, list)

    def test_get_contacts_updated_since_returns_list(self):
        """Test that get_contacts_updated_since returns a list."""
        attio = AttioIntegration(api_key="test-key")

        result = attio.get_contacts_updated_since(
            since=date.today() - timedelta(days=1)
        )

        assert isinstance(result, list)

    def test_get_deals_by_stage_returns_list(self):
        """Test that get_deals_by_stage returns a list."""
        attio = AttioIntegration(api_key="test-key")

        result = attio.get_deals_by_stage("Negotiating")

        assert isinstance(result, list)

    def test_create_webhook_returns_dict(self):
        """Test that create_webhook returns a dict."""
        attio = AttioIntegration(api_key="test-key")

        result = attio.create_webhook(
            event_type="contact.updated",
            webhook_url="https://example.com/webhook",
        )

        assert isinstance(result, dict)
