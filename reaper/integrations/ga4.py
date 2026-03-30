"""Google Analytics 4 Data API integration.

Fetches:
- Daily traffic metrics by source/medium
- Conversion data
- User engagement metrics
"""

from datetime import date, timedelta
from typing import Any

from reaper.integrations.base import BaseIntegration
from reaper.core.config import settings


class GA4Integration(BaseIntegration):
    """
    Google Analytics 4 Data API client.

    Uses service account authentication (not OAuth 2.0).
    """

    BASE_URL = "https://analyticsdata.googleapis.com/v1beta"

    def __init__(self, credentials_path: str | None = None):
        """
        Initialize GA4 integration.

        Args:
            credentials_path: Path to Google service account JSON file
        """
        super().__init__()
        self.credentials_path = credentials_path or settings.google_credentials_path
        # TODO: Load service account credentials and create authenticated client

    def fetch_daily_metrics(
        self,
        property_id: str,
        start_date: date,
        end_date: date,
    ) -> list[dict[str, Any]]:
        """
        Fetch daily traffic metrics by source and medium.

        Args:
            property_id: GA4 property ID (numeric string)
            start_date: Start date for metrics
            end_date: End date for metrics

        Returns:
            List of dicts with keys: date, source, medium, sessions, conversions, revenue
        """
        # TODO: Implement actual GA4 API call
        # Uses Google Analytics Data API (not Universal Analytics)
        # Returns rows with dimensions (date, sessionSource, sessionMedium)
        # and metrics (sessions, conversions, totalRevenue)
        return []

    def fetch_page_metrics(
        self,
        property_id: str,
        start_date: date,
        end_date: date,
    ) -> list[dict[str, Any]]:
        """
        Fetch metrics by page path.

        Args:
            property_id: GA4 property ID
            start_date: Start date for metrics
            end_date: End date for metrics

        Returns:
            List of dicts with keys: pagePath, sessions, bounceRate, timeOnPage
        """
        # TODO: Implement actual GA4 API call
        # Dimensions: pagePath, pageTitle
        # Metrics: sessions, bounceRate, averageSessionDuration
        return []

    def get_conversion_rate(
        self,
        property_id: str,
        start_date: date | None = None,
        end_date: date | None = None,
    ) -> float:
        """
        Calculate overall conversion rate.

        Args:
            property_id: GA4 property ID
            start_date: Start date (default: 30 days ago)
            end_date: End date (default: today)

        Returns:
            Conversion rate as percentage (0-100)
        """
        if start_date is None:
            end_date = date.today()
            start_date = end_date - timedelta(days=30)
        if end_date is None:
            end_date = date.today()

        # TODO: Query GA4 for total conversions and sessions
        # conversion_rate = (total_conversions / total_sessions) * 100
        return 0.0
